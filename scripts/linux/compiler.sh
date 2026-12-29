#!/usr/bin/env bash
set -euo pipefail

# cyjin-yl/UniXNU-tb371fc PR 36. Verify the compiler patch before use.
source_url=https://raw.githubusercontent.com/cyjin-yl/UniXNU-tb371fc/HEAD
curl -fsSL --retry 3 "$source_url/patches/llvm-ptrauth-authenticated-null.patch" -o auth-null.patch
sha256sum -c - <<'SUMS'
ed12e7827da84202aaf612a7e42e3b835bc7404a7eef5f0e4d8ca0ce2692947f  auth-null.patch
SUMS
python3 - <<'PY'
from pathlib import Path
Path("kernel-abi.patch").write_bytes(Path("../../../downstream/patches/linux/arm64e-kernel-abi.patch").read_bytes())
path = Path("setup-toolchain.py")
text = path.read_text()
line = "        run(['git', '-C', src, 'apply', HERE / 'llvm-xnu-builtin-type.patch'])"
if text.count(line) != 1:
    raise SystemExit("Review upstream LLVM build before applying the kernel ABI patch")
extra = [line.replace("llvm-xnu-builtin-type.patch", name) for name in ("auth-null.patch", "kernel-abi.patch")]
text = text.replace(line, "\n".join([line, *extra]))
path.write_text(text)
PY
sed -i "s/'-DCMAKE_BUILD_TYPE=Release', '-DLLVM_ENABLE_ASSERTIONS=ON'/'-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_CXX_FLAGS_RELEASE=-O1 -DNDEBUG', '-DLLVM_USE_LINKER=lld', '-DLLVM_ENABLE_ASSERTIONS=ON'/" setup-toolchain.py
grep -q -- '-DLLVM_USE_LINKER=lld' setup-toolchain.py
key=$({ sha256sum setup-toolchain.py llvm-xnu-builtin-type.patch auth-null.patch kernel-abi.patch; clang --version; } | sha256sum | cut -d' ' -f1)
echo "key=linux-sheng-clang-ubuntu24-x64-$key" >> "$GITHUB_OUTPUT"
sudo install -d -o "$USER" "$UNIXNU_TOOLCHAIN"
