"""Check IOService::_Dispatch code generation in the final arm64e fileset."""
import argparse
from pathlib import Path
import runpy
import struct

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

commands = runpy.run_path(str(Path(__file__).with_name("compare-kernels.py")))["commands"]
DISPATCH = b"__ZN9IOService9_DispatchEPS_5IORPC"


def function(data):
    entries = []
    for cmd, p, n in commands(data, 0):
        if cmd == 0x80000035:
            offset, name = struct.unpack_from("<QI", data, p + 16)
            if data[p + name:p + n].split(b"\0", 1)[0] == b"com.apple.kernel":
                entries.append(offset)
    base, = entries
    segments = []
    symbols = {}
    for cmd, p, _ in commands(data, base):
        if cmd == 25:
            vm, _, off, size = struct.unpack_from("<4Q", data, p + 24)
            segments.append((vm, off, size))
        elif cmd == 2:
            off, count, st, sz = struct.unpack_from("<4I", data, p + 8)
            for k, t, _, _, address in struct.iter_unpack("<IBBHQ", memoryview(data)[off:off + count * 16]):
                if 0 < k < sz and t & 0xee == 0x0e:
                    symbols[data[st + k:data.index(b"\0", st + k, st + sz)]] = address
    start = symbols[DISPATCH]
    end = min(addr for addr in symbols.values() if addr > start)
    offset, = [off + start - vm for vm, off, size in segments if vm <= start < end <= vm + size]
    if not 0 < end - start <= 256 * 1024 or offset + end - start > len(data):
        raise ValueError("invalid dispatch bounds")
    return data[offset:offset + end - start], start, struct.unpack_from("<I", data, base + 8)[0]


def inspect(data):
    code, start, sub = function(data)
    ins = list(Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN).disasm(code, start))
    if len(ins) * 4 != len(code):
        raise ValueError("incomplete disassembly")
    calls = pairs = bad = 0
    for i, op in enumerate(ins):
        if op.mnemonic == "blraa":
            calls += 1
        if (op.mnemonic, op.op_str) != ("pacia", "x16, x17"):
            continue
        before = [x.op_str for x in ins[max(0, i - 3):i] if x.mnemonic == "mov" and x.op_str.startswith("x17, #")]
        after = None
        targets = {"x16"}
        for nxt in ins[i + 1:i + 8]:
            if nxt.mnemonic.startswith(("pac", "aut")):
                break
            if nxt.mnemonic == "mov" and nxt.op_str.endswith(", x16"):
                targets.add(nxt.op_str.split(",")[0])
            if nxt.mnemonic == "mov" and nxt.op_str.startswith("x17, #"):
                after = nxt.op_str
            if nxt.mnemonic == "blraa":
                if before and after and nxt.op_str in {f"{reg}, x17" for reg in targets}:
                    pairs += 1
                    bad += before[-1] != after
                break
    print(f"kernel={sub:#x} dispatch={len(code)} bytes calls={calls} short_pairs={pairs} mismatches={bad}")
    if bad or not any(i.mnemonic == "pacia" for i in ins) or not any(i.mnemonic == "bl" for i in ins):
        raise ValueError("unexpected code shape or inconsistent arm64e call signatures")
    if sub != 0xc0000002:
        print("ABI flag differs from Apple kernel. Offline testing only.")
    return sub


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("--require-kernel-abi", action="store_true")
    args = parser.parse_args()
    if inspect(args.kernel.read_bytes()) != 0xc0000002 and args.require_kernel_abi:
        raise SystemExit("Kernel ABI flag missing")
