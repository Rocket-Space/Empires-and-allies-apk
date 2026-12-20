#!/usr/bin/env python3
import argparse
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "EmpiresAndAlliesRecovery/1.0 (+phase4f; respectful, low-volume)"

SIGNATURES = [
    ("swf", (b"FWS", b"CWS", b"ZWS")),
    ("png", (b"\x89PNG\r\n\x1a\n",)),
    ("jpeg", (b"\xff\xd8\xff",)),
    ("gif", (b"GIF87a", b"GIF89a")),
    ("zip", (b"PK\x03\x04",)),
    ("gzip", (b"\x1f\x8b",)),
]

TEXT_TYPES = ("xml", "json", "html", "text")


def detect_type(data, content_type):
    for kind, prefixes in SIGNATURES:
        if any(data.startswith(prefix) for prefix in prefixes):
            return kind
    sample = data[:512].lstrip(b"\xef\xbb\xbf \t\r\n")
    lowered = sample.lower()
    if lowered.startswith(b"<html") or lowered.startswith(b"<!doctype html"):
        return "html"
    if lowered.startswith(b"<?xml") or (lowered.startswith(b"<") and b">" in sample):
        return "xml"
    if lowered.startswith(b"{") or lowered.startswith(b"["):
        try:
            json.loads(data.decode("utf-8"))
            return "json"
        except Exception:
            pass
    declared = (content_type or "").split(";")[0].strip().lower()
    if declared.startswith("text/") or declared in ("application/xml", "application/json"):
        return "text"
    return "unknown"


def category_for(kind, fallback):
    if kind == "swf":
        return "swf"
    if kind in ("png", "jpeg", "gif"):
        return "images"
    if kind in ("xml", "json"):
        return "manifests"
    return fallback or "unknown"


def fetch(url, timeout, retries, delay):
    last_error = None
    for attempt in range(retries):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.geturl(), response.status, response.headers.get("Content-Type", ""), response.read()
        except urllib.error.HTTPError as error:
            last_error = f"HTTP {error.code}"
            if error.code in (404, 403, 410):
                break
        except Exception as error:
            last_error = str(error)
        if attempt + 1 < retries:
            time.sleep(delay * (attempt + 1))
    raise RuntimeError(last_error)


def unique_path(root, name, digest):
    safe = os.path.basename(urllib.parse.urlparse(name).path) or "file"
    candidate = os.path.join(root, safe)
    if not os.path.exists(candidate):
        return candidate
    with open(candidate, "rb") as handle:
        existing = hashlib.sha256(handle.read()).hexdigest()
    if existing == digest:
        return candidate
    return os.path.join(root, digest[:12] + "_" + safe)


def main():
    parser = argparse.ArgumentParser(description="Download verified CDN/Wayback candidates with a reproducible manifest")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="recovery/cdn")
    parser.add_argument("--manifest", default="recovery/cdn/manifest.json")
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--delay", type=int, default=3)
    parser.add_argument("--pause", type=float, default=2.0)
    args = parser.parse_args()

    with open(args.input, encoding="utf-8") as handle:
        candidates = json.load(handle)
    if isinstance(candidates, dict):
        candidates = candidates.get("entries", [])

    entries = []
    known = {}
    if os.path.exists(args.manifest):
        with open(args.manifest, encoding="utf-8") as handle:
            previous = json.load(handle)
        entries = previous.get("entries", [])
        for entry in entries:
            if entry.get("status") == "recovered" and entry.get("sha256"):
                known[entry["url"]] = entry
                known.setdefault(entry["sha256"], entry)

    totals = {"requested": len(candidates), "recovered": 0, "duplicates": 0, "rejected": 0, "failed": 0, "skipped": 0}

    for candidate in candidates:
        url = candidate["url"]
        if url in known:
            totals["skipped"] += 1
            continue
        record = {
            "url": url,
            "original_url": candidate.get("original_url"),
            "wayback_timestamp": candidate.get("wayback_timestamp"),
            "evidence": candidate.get("evidence"),
            "category_hint": candidate.get("category"),
            "recovered_at": None,
            "status": None,
            "http_code": None,
            "final_url": None,
            "content_type": None,
            "detected_type": None,
            "size": None,
            "sha256": None,
            "file": None,
            "error": None,
        }
        try:
            final_url, status, content_type, data = fetch(url, args.timeout, args.retries, args.delay)
            record.update({"http_code": status, "final_url": final_url, "content_type": content_type})
            kind = detect_type(data, content_type)
            record["detected_type"] = kind
            if kind in ("html", "text") or not data:
                record["status"] = "rejected"
                record["error"] = f"contenido no valido ({kind}, {len(data)} bytes)"
                totals["rejected"] += 1
            else:
                digest = hashlib.sha256(data).hexdigest()
                record.update({"sha256": digest, "size": len(data)})
                if digest in known:
                    record["status"] = "duplicate"
                    record["file"] = known[digest]["file"]
                    totals["duplicates"] += 1
                else:
                    category = category_for(kind, candidate.get("category"))
                    directory = os.path.join(args.output, category)
                    os.makedirs(directory, exist_ok=True)
                    path = unique_path(directory, candidate.get("filename") or url, digest)
                    with open(path, "wb") as handle:
                        handle.write(data)
                    record["status"] = "recovered"
                    record["file"] = os.path.relpath(path, args.output)
                    record["recovered_at"] = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
                    totals["recovered"] += 1
                known[url] = record
                known.setdefault(digest, record)
        except Exception as error:
            record["status"] = "failed"
            record["error"] = str(error)
            totals["failed"] += 1
        entries.append(record)
        if record["status"] != "skipped":
            print(record["status"], url, record.get("sha256") or record.get("error"))
        time.sleep(args.pause)

    manifest = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        "output_root": args.output,
        "totals": totals,
        "entries": entries,
    }
    os.makedirs(os.path.dirname(args.manifest) or ".", exist_ok=True)
    with open(args.manifest, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps(totals, ensure_ascii=False))
    return 0 if totals["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
