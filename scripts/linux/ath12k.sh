#!/usr/bin/env bash
set -euo pipefail

wifi="$GITHUB_WORKSPACE/device/drivers/Ath12kWifi"
bin="$RUNNER_TEMP/sheng-ath12k/bin"
mkdir -p "$bin"
# GNU patch treats unequal edge context as a file boundary at fuzz=0.
# Restrict Git to upstream's generated copies, outside the parent repo.
cat > "$bin/patch" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
wifi="$GITHUB_WORKSPACE/device/drivers/Ath12kWifi"
if [[ "$PWD" == "$wifi/out/ath12k-src" && $# == 6 &&
      "$1 $2 $3 $4 $5" == "--batch --forward --fuzz=0 -p1 -i" &&
      "$6" == "$wifi"/tools/patches/ath12k-*.patch ]]; then
  export GIT_CEILING_DIRECTORIES="$wifi/out"
  exec git apply -p1 "$6"
fi
exec /usr/bin/patch "$@"
SH
chmod +x "$bin/patch"
export PATH="$bin:$PATH"
echo "$bin" >> "$GITHUB_PATH"
bash "$wifi/tools/prepare.sh"
