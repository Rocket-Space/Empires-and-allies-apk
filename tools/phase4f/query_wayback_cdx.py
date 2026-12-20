#!/usr/bin/env python3
import argparse
import datetime
import json
import sys
import time
import urllib.parse
import urllib.request

CDX_ENDPOINT = "https://web.archive.org/cdx/search/cdx"
USER_AGENT = "EmpiresAndAlliesRecovery/1.0 (+phase4f; respectful, low-volume)"


def fetch(url, timeout, retries, delay):
    last_error = None
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read().decode("utf-8", "replace")
            if "<html" in body.lower() or "Temporarily Offline" in body:
                raise RuntimeError("Wayback returned an HTML error page")
            return body
        except Exception as error:
            last_error = error
            if attempt + 1 < retries:
                time.sleep(delay * (attempt + 1))
    raise RuntimeError(str(last_error))


def parse_entries(body):
    entries = []
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        fields = line.split(" ")
        if len(fields) < 5:
            continue
        entries.append({
            "timestamp": fields[0],
            "original": fields[1],
            "statuscode": fields[2],
            "mimetype": fields[3],
            "length": int(fields[4]) if fields[4].isdigit() else None,
        })
    return entries


def main():
    parser = argparse.ArgumentParser(description="Query the Wayback CDX API and store the raw capture index")
    parser.add_argument("--host", required=True)
    parser.add_argument("--match-type", default="prefix", choices=["prefix", "domain", "exact"])
    parser.add_argument("--filter", default=None)
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--delay", type=int, default=10)
    parser.add_argument("--collapse", default="urlkey")
    args = parser.parse_args()

    params = {
        "url": args.host,
        "matchType": args.match_type,
        "output": "json",
        "fl": "timestamp,original,statuscode,mimetype,length",
        "collapse": args.collapse,
        "limit": str(args.limit),
    }
    if args.filter:
        params["filter"] = args.filter
    query_url = CDX_ENDPOINT + "?" + urllib.parse.urlencode(params)

    body = fetch(query_url, args.timeout, args.retries, args.delay)
    try:
        rows = json.loads(body) if body.strip() else []
    except json.JSONDecodeError:
        rows = parse_entries(body)
        result = {"query": query_url, "host": args.host, "filter": args.filter, "entries": rows}
    else:
        if not rows:
            result = {"query": query_url, "host": args.host, "filter": args.filter, "entries": []}
        else:
            header = rows[0]
            entries = []
            for row in rows[1:]:
                record = dict(zip(header, row))
                if record.get("length", "").isdigit():
                    record["length"] = int(record["length"])
                entries.append(record)
            result = {"query": query_url, "host": args.host, "filter": args.filter, "entries": entries}

    result["captured_at"] = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print(f"{args.output}: {len(result['entries'])} capturas")
    for entry in result["entries"][:20]:
        print(entry["timestamp"], entry["original"], entry.get("statuscode"), entry.get("mimetype"))


if __name__ == "__main__":
    sys.exit(main())
