"""Report only aggregate kernel metadata for cross-host comparison."""
import hashlib
import os
from pathlib import Path
import struct

def sha(payload):
    return hashlib.sha256(payload).hexdigest()

def inspect(data):
    magic, cpu, sub, kind, n, size, *_ = struct.unpack_from("<8I", data)
    assert magic == 0xFEEDFACF and cpu == 0x100000c
    names = []
    addr = None
    i = 32
    for _ in range(n):
        cmd, length = struct.unpack_from("<2I", data, i)
        assert length >= 8 and i + length <= 32 + size
        if cmd == 0x19 and data[i+8:i+24].rstrip(b"\0") == b"__TEXT":
            addr, = struct.unpack_from("<Q", data, i + 24)
        if cmd == 0x80000035:
            offset, = struct.unpack_from("<I", data, i + 24)
            names.append(data[i+offset:i+length].split(b"\0", 1)[0].decode())
        i += length
    assert i == 32 + size
    return dict(size=len(data), sha256=sha(data), cpu=hex(cpu), subtype=hex(sub),
                filetype=kind, text=hex(addr) if addr is not None else None,
                fileset_count=len(names), names_sha=sha("\n".join(sorted(names)).encode()))

if __name__ == '__main__':
    kernels = list(Path("out").rglob("kernel.macho"))
    if not kernels:
        raise SystemExit("No final kernel.macho")
    for path in kernels:
        facts = inspect(path.read_bytes())
        print(path, facts)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            print(path, facts, file=f)
        assert facts["filetype"] == 12
