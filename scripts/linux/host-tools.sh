#!/usr/bin/env bash
set -euo pipefail

# Ubuntu's default objcopy lacks the Mach-O operations used by ShengUfs.
# The upstream panic screen also exceeds its size limit with host Clang 18.
# Keep these host tools separate from the patched XNU cross-compiler.
major=$(curl -fsSL --retry 3 https://apt.llvm.org/llvm.sh | sed -n 's/^CURRENT_LLVM_STABLE=\([0-9]*\)$/\1/p')
[[ "$major" =~ ^[0-9]+$ ]]
curl -fsSL --retry 3 https://apt.llvm.org/llvm-snapshot.gpg.key -o llvm.asc
test "$(gpg --batch --show-keys --with-colons llvm.asc | awk -F: '$1=="fpr" {print $10; exit}')" = 6084F3CF814B57C1CF12EFD515CF4D18AF4F7421
sudo install -m 644 llvm.asc /usr/share/keyrings/sheng-llvm.asc
echo "deb [signed-by=/usr/share/keyrings/sheng-llvm.asc] https://apt.llvm.org/noble/ llvm-toolchain-noble-$major main" | sudo tee /etc/apt/sources.list.d/sheng-llvm.list
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends "clang-$major" "llvm-$major" "lld-$major"
echo "SHENG_HOST_LLVM=/usr/lib/llvm-$major/bin" >> "$GITHUB_ENV"
bin="$RUNNER_TEMP/sheng-host/bin"
mkdir -p "$bin"
ln -s "/usr/lib/llvm-$major/bin/llvm-objcopy" "$bin/llvm-objcopy"
cat > "$bin/brew" <<'SH'
#!/usr/bin/env bash
set -eu
if [[ $# == 2 && $1 == --prefix && $2 == llvm ]]; then
  dirname "$(dirname "$(readlink -f "$(command -v llvm-objcopy)")")"
else
  echo "Unexpected brew lookup in Linux kernel build" >&2
  exit 1
fi
SH
chmod +x "$bin/brew"
echo "$bin" >> "$GITHUB_PATH"
