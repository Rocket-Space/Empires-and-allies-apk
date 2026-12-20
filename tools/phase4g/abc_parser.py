#!/usr/bin/env python3
import hashlib


def read_u30(data, offset):
    result = 0
    shift = 0
    while True:
        byte = data[offset]
        offset += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, offset
        shift += 7


def read_traits(data, offset, strings):
    count, offset = read_u30(data, offset)
    traits = []
    for _ in range(count):
        name_index, offset = read_u30(data, offset)
        kind = data[offset]
        offset += 1
        record = {"name": strings[name_index] if name_index < len(strings) else "", "kind": kind & 0x0F}
        form = kind & 0x0F
        if form in (0, 6):
            _, offset = read_u30(data, offset)
            _, offset = read_u30(data, offset)
            vindex, offset = read_u30(data, offset)
            if vindex:
                offset += 1
        elif form in (1, 2, 3, 5):
            _, offset = read_u30(data, offset)
            method, offset = read_u30(data, offset)
            record["method"] = method
        elif form == 4:
            _, offset = read_u30(data, offset)
            _, offset = read_u30(data, offset)
        if kind & 0x40:
            metadata_count, offset = read_u30(data, offset)
            for _ in range(metadata_count):
                _, offset = read_u30(data, offset)
        traits.append(record)
    return traits, offset


def parse_abc(payload):
    name_end = payload.find(b"\0", 4)
    abc_name = payload[4:name_end].decode("utf-8", "replace") if name_end >= 0 else ""
    data = payload[name_end + 1:] if name_end >= 0 else payload[4:]
    if len(data) < 4:
        return {"name": abc_name, "strings": [], "classes": {}, "method_bodies": {}}
    offset = 4
    int_count, offset = read_u30(data, offset)
    for _ in range(max(0, int_count - 1)):
        _, offset = read_u30(data, offset)
    uint_count, offset = read_u30(data, offset)
    for _ in range(max(0, uint_count - 1)):
        _, offset = read_u30(data, offset)
    double_count, offset = read_u30(data, offset)
    offset += max(0, double_count - 1) * 8
    string_count, offset = read_u30(data, offset)
    strings = [""]
    for _ in range(max(0, string_count - 1)):
        length, offset = read_u30(data, offset)
        strings.append(data[offset:offset + length].decode("utf-8", "replace"))
        offset += length
    namespace_count, offset = read_u30(data, offset)
    namespaces = [""]
    for _ in range(max(0, namespace_count - 1)):
        offset += 1
        name_index, offset = read_u30(data, offset)
        namespaces.append(strings[name_index] if name_index < len(strings) else "")
    ns_set_count, offset = read_u30(data, offset)
    for _ in range(max(0, ns_set_count - 1)):
        offset = skip_u30_array(data, offset)
    multiname_count, offset = read_u30(data, offset)
    multinames = [None]
    for multiname_index in range(max(0, multiname_count - 1)):
        kind = data[offset]
        offset += 1
        if kind in (0x07, 0x0D):
            namespace, offset = read_u30(data, offset)
            name, offset = read_u30(data, offset)
            prefix = namespaces[namespace] if namespace < len(namespaces) else ""
            multinames.append(f"{prefix}::{strings[name]}" if prefix else strings[name])
        elif kind in (0x09, 0x0E):
            _, offset = read_u30(data, offset)
            _, offset = read_u30(data, offset)
            multinames.append(None)
        elif kind in (0x0F, 0x10):
            name, offset = read_u30(data, offset)
            multinames.append(strings[name])
        elif kind in (0x11, 0x12, 0x13, 0x14):
            multinames.append(None)
        elif kind in (0x1B, 0x1C):
            _, offset = read_u30(data, offset)
            multinames.append(None)
        elif kind in (0x1D, 0x1E):
            _, offset = read_u30(data, offset)
            count, offset = read_u30(data, offset)
            for _ in range(count):
                _, offset = read_u30(data, offset)
            multinames.append(None)
        elif kind in (0x1F, 0x20):
            _, offset = read_u30(data, offset)
            _, offset = skip_u30_array(data, offset)
            multinames.append(None)
        else:
            raise ValueError(f"multiname kind desconocido {kind:#x} en {abc_name}, indice {multiname_index}, offset {offset - 1}")
    methods = []
    method_count, offset = read_u30(data, offset)
    for _ in range(method_count):
        param_count, offset = read_u30(data, offset)
        return_type, offset = read_u30(data, offset)
        for _ in range(param_count):
            _, offset = read_u30(data, offset)
        name_index, offset = read_u30(data, offset)
        flags = data[offset]
        offset += 1
        if flags & 0x08:
            optional_count, offset = read_u30(data, offset)
            for _ in range(optional_count):
                _, offset = read_u30(data, offset)
                offset += 1
        if flags & 0x80:
            for _ in range(param_count):
                _, offset = read_u30(data, offset)
        methods.append({
            "name": strings[name_index] if name_index < len(strings) else "",
            "params": param_count,
            "return": multinames[return_type] if return_type < len(multinames) else None,
            "flags": flags,
        })
    method_name_list = [method["name"] for method in methods]
    metadata_count, offset = read_u30(data, offset)
    for _ in range(metadata_count):
        _, offset = read_u30(data, offset)
        item_count, offset = read_u30(data, offset)
        for _ in range(item_count):
            _, offset = read_u30(data, offset)
            _, offset = read_u30(data, offset)
    class_count, offset = read_u30(data, offset)
    instances = []
    for _ in range(class_count):
        name_index, offset = read_u30(data, offset)
        super_index, offset = read_u30(data, offset)
        flags = data[offset]
        offset += 1
        if flags & 0x08:
            _, offset = read_u30(data, offset)
        interface_count, offset = read_u30(data, offset)
        interfaces = []
        for _ in range(interface_count):
            interface, offset = read_u30(data, offset)
            interfaces.append(interface)
        init, offset = read_u30(data, offset)
        traits, offset = read_traits(data, offset, strings)
        instances.append({
            "name": multinames[name_index] if name_index < len(multinames) else None,
            "super": multinames[super_index] if super_index < len(multinames) else None,
            "interfaces": interfaces,
            "init": init,
            "traits": traits,
        })
    class_infos = []
    for _ in range(class_count):
        init, offset = read_u30(data, offset)
        traits, offset = read_traits(data, offset, strings)
        class_infos.append({"init": init, "traits": traits})
    script_count, offset = read_u30(data, offset)
    for _ in range(script_count):
        _, offset = read_u30(data, offset)
        _, offset = read_traits(data, offset, strings)
    method_bodies = {}
    body_count, offset = read_u30(data, offset)
    for body_index in range(body_count):
        method_index, offset = read_u30(data, offset)
        for _ in range(4):
            _, offset = read_u30(data, offset)
        code_length, offset = read_u30(data, offset)
        if offset + code_length > len(data):
            raise ValueError(f"method body {body_index} (method {method_index}) declara {code_length} bytes en offset {offset}, ABC de {len(data)}")
        code = data[offset:offset + code_length]
        offset += code_length
        method_bodies[method_index] = hashlib.sha256(code).hexdigest()
        exception_count, offset = read_u30(data, offset)
        for _ in range(exception_count):
            for _ in range(5):
                _, offset = read_u30(data, offset)
        _, offset = read_traits(data, offset, strings)
    classes = {}
    for index, instance in enumerate(instances):
        if not instance["name"]:
            continue
        methods = {}
        if instance["init"] in method_bodies:
            methods["<init>"] = method_bodies[instance["init"]]
        for trait in instance["traits"]:
            if "method" in trait:
                methods[trait["name"]] = method_bodies.get(trait["method"])
        info = class_infos[index]
        if info["init"] in method_bodies:
            methods["<cinit>"] = method_bodies[info["init"]]
        for trait in info["traits"]:
            if "method" in trait:
                methods[trait["name"]] = method_bodies.get(trait["method"])
        classes[instance["name"]] = {
            "super": instance["super"],
            "interfaces": instance["interfaces"],
            "methods": methods,
        }
    return {
        "name": abc_name,
        "strings": strings,
        "classes": classes,
        "method_bodies": method_bodies,
        "method_count": method_count,
        "method_names": method_name_list,
    }


def skip_u30_array(data, offset):
    count, offset = read_u30(data, offset)
    for _ in range(count):
        _, offset = read_u30(data, offset)
    return offset
