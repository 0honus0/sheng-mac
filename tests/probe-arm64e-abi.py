"""Use the actual lab Clang. No XNU checkout, SDK or device is needed."""
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

clang = sys.argv[1]
source = 'int invoke(int (*fn)(int), int x) { return fn(x); }\n'
with tempfile.TemporaryDirectory() as tmp:
    obj = Path(tmp) / 'check.o'
    for arch, lang, flags, expected in [
        ('arm64e', 'c', [], 0x80000002),
        ('arm64e', 'c', ['-mkernel'], 0xc0000002),
        ('arm64e', 'c++', ['-fapple-kext', '-fno-exceptions'], 0xc0000002),
        ('arm64e', 'assembler-with-cpp', ['-mkernel'], 0xc0000002),
        ('arm64e', 'assembler-with-cpp', [], 0x80000002),
        ('arm64', 'c', ['-mkernel'], 0),
    ]:
        args = [clang, '-target', arch + '-apple-ios27.0', '-x', lang, *flags, '-']
        asm = lang == 'assembler-with-cpp'
        body = '.text\n_test:\n  ret\n' if asm else source
        subprocess.run(args + ['-c', '-o', obj], check=True, text=True, input=body)
        actual = struct.unpack_from('<I', obj.read_bytes(), 8)[0]
        print(arch, lang, *flags, hex(actual))
        if actual != expected:
            raise SystemExit(f'expected {expected:#x}, got {actual:#x}')
        if lang == 'c' and arch == 'arm64e':
            ir = subprocess.check_output(args + ['-S', '-emit-llvm', '-o', '-'],
                                         text=True, input=source)
            signed = re.search(r'"ptrauth"\(i32 0, i64 (-?\d+)\)', ir)
            if not signed or bool(int(signed[1])) != bool(flags):
                raise SystemExit('unexpected indirect-call pointer discrimination')
