"""Offline comparison of two 16K sheng kernel.macho files. Never modifies the inputs.

Usage: python3 scripts/compare-kernels.py MACOS_KERNEL LINUX_KERNEL
Exit 1 means differences need review. Equal metadata is not a boot test.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

PAGE = 16384
ARM64 = 0x100000C
KERNEL_ARM64E = 0xC0000002


def require(ok, message):
    if not ok:
        raise ValueError(message)


def commands(data, base):
    magic, cpu, sub, kind, count, size = struct.unpack_from("<6I", data, base)
    pos = base + 32
    end = pos + size
    require(magic == 0xFEEDFACF and cpu == ARM64 and end <= len(data), "bad Mach-O header")
    for _ in range(count):
        require(pos + 8 <= end, "short command header")
        cmd, length = struct.unpack_from("<II", data, pos)
        require(length >= 8 and pos + length <= end, "bad command size")
        yield cmd, pos, length
        pos += length
    require(pos == end, "inconsistent Mach-O load commands")


def symbols(data, base):
    # LC_SYMTAB in a fileset entry uses offsets in the outer file.
    tables = [(p, size) for c, p, size in commands(data, base) if c == 2]
    require(len(tables) == 1 and tables[0][1] >= 24, "missing or malformed LC_SYMTAB")
    sym, n, st, sz = struct.unpack_from("<4I", data, tables[0][0] + 8)
    end = sym + n * 16
    require(end <= len(data) and st + sz <= len(data), "invalid symbol bounds")
    public, vtables = set(), set()
    for k, t, _, _, _ in struct.iter_unpack("<IBBHQ", memoryview(data)[sym:end]):
        if not k or t & 0xE0 or not (t & 0x0E):
            continue
        require(k < sz, "bad string offset")
        name = data[st + k:data.index(b"\0", st + k, st + sz)]
        if t & 1:
            public.add(name)
        if name.startswith(b"__ZTV"):
            vtables.add(name)
    return public, vtables


def inspect(data):
    require(len(data) % PAGE == 0, "file size is not a multiple of 16 KiB")
    require(struct.unpack_from("<II", data, 8) == (KERNEL_ARM64E, 12), "expected arm64e fileset")
    entries, segments, exports, tables = {}, {}, {}, {}
    for cmd, p, n in commands(data, 0):
        if cmd == 25:
            require(n >= 72, "short LC_SEGMENT_64")
            raw, vm, length, start, size, maximum, initial = struct.unpack_from("<16s4Q2I", data, p + 8)
            name = raw.rstrip(b"\0").decode()
            require(vm % PAGE == start % PAGE == 0 and start + size <= len(data), "invalid segment")
            require(name not in segments, "duplicate segment")
            segments[name] = (vm, length, maximum, initial)
        if cmd == 0x80000035:
            require(n >= 32, "short LC_FILESET_ENTRY")
            base, rel = struct.unpack_from("<QI", data, p + 16)
            require(32 <= rel < n and base + 32 <= len(data), "bad entry bounds")
            name = data[p + rel:data.index(b"\0", p + rel, p + n)].decode()
            require(name and name not in entries, "duplicate or empty entry")
            entries[name] = struct.unpack_from("<II", data, base + 8)
            exports[name], tables[name] = symbols(data, base)
    require("__TEXT" in segments and "com.apple.kernel" in entries, "missing kernel")
    return dict(sha256=hashlib.sha256(data).hexdigest(), size=len(data), segments=segments,
                entries=entries, exports=exports, vtables=tables)


def compare(ref, test):
    def changes(key):
        return {name: {"missing": len(expected - test[key][name]), "extra": len(test[key][name] - expected)}
                for name, expected in ref[key].items() if name in test[key] and expected != test[key][name]}

    def summary(r):
        return dict(sha256=r["sha256"], size=r["size"], filesets=len(r["entries"]),
                    kernel_subtype=hex(r["entries"]["com.apple.kernel"][0]),
                    segments=len(r["segments"]), exports=sum(map(len, r["exports"].values())),
                    vtables=sum(map(len, r["vtables"].values())))

    left, right = ref["segments"], test["segments"]
    return {
        "reference": summary(ref), "candidate": summary(test),
        "same_entries_and_order": list(ref["entries"]) == list(test["entries"]),
        "entry_header_changes": [k for k, v in ref["entries"].items() if test["entries"].get(k) != v],
        "same_base": left["__TEXT"][0] == right["__TEXT"][0],
        "same_segment_permissions": {k: v[2:] for k, v in left.items()} == {k: v[2:] for k, v in right.items()},
        "vm_size_deltas": {k: right[k][1] - v[1] for k, v in left.items() if k in right and right[k][1] != v[1]},
        "export_name_changes": changes("exports"), "vtable_name_changes": changes("vtables"),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference", type=Path)
    cli.add_argument("candidate", type=Path)
    args = cli.parse_args()
    result = compare(inspect(args.reference.read_bytes()), inspect(args.candidate.read_bytes()))
    print(json.dumps(result, indent=2))
    if (not all(result[k] for k in ("same_entries_and_order", "same_base", "same_segment_permissions"))
            or any(result[k] for k in ("entry_header_changes", "export_name_changes", "vtable_name_changes"))
            or result["candidate"]["kernel_subtype"] != hex(KERNEL_ARM64E)):
        raise SystemExit(1)
