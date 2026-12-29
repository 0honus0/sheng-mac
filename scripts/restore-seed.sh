#!/usr/bin/env bash
set -euo pipefail
umask 077
: "${ARTIFACT_PASSWORD:?Missing original archive password}"
: "${WORK_DIR:?Missing build directory}"
[[ "${PLATFORM_ID:-}" =~ ^[0-9a-fA-F]{8}$ ]] || { echo "Invalid platform ID" >&2; exit 1; }
archive=installation-seed.7z
digest=d7b3f8796641aa0e825ad4e6aa2bade5e8f06c7eced81ca222e094722e9f5fb4
curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' -o "$archive" \
  "https://github.com/0honus0/sheng-mac/releases/download/macos-seed-v1/$archive"
echo "$digest  $archive" | shasum -a 256 -c -
mkdir restored
if command -v 7zz >/dev/null; then seven=7zz; else seven=7z; fi
"$seven" x -p"$ARTIFACT_PASSWORD" -orestored "$archive" >/dev/null 2>&1 || {
  echo "Failed to extract original installation seed" >&2
  exit 1
}
grep -Fqx "macOS account $UNIXNU_LAB_USER" restored/revisions.txt || {
  echo "Original installation account required" >&2
  exit 1
}
python3 - <<'PY'
from pathlib import Path
import hashlib, json
root = Path("restored")
meta = json.loads((root / "inputs.json").read_text())
pkg = json.loads((root / "package.manifest.json").read_text())["runtime"]
with (root / "data.dbr").open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
if not digest == meta["inputs"]["data_ramdisk"]["sha256"] == pkg["inputs"]["data_ramdisk"]:
    raise SystemExit("Seed hash mismatch")
if not meta["data_volume_uuid"] or meta["data_volume_uuid"] != pkg["data_volume_uuid"]:
    raise SystemExit("Data UUID mismatch")
for volume in ("OS", "SystemOS", "App"):
    assets = root / "root-assets"
    policy = assets / "policies" / volume
    report = json.loads((policy / "verification.json").read_text())
    if (assets / "tables" / f"{volume}.bin").stat().st_size != report["blocks_verified"] * 32:
        raise SystemExit("Bad root table size")
    for file in ("manifest.header.bin", "trusted-key.bin"):
        if not (policy / file).stat().st_size:
            raise SystemExit("Empty root policy")
PY
mkdir -p "$WORK_DIR/runtime"
cp restored/data.dbr restored/inputs.json "$WORK_DIR/runtime/"
cp -R restored/root-assets .
cp -R root-assets/policies "$WORK_DIR/policies"
cp -R root-assets/policies/. device/scripts/policies/macos-27.3-26C5035r/
echo "Original seed and root verification files restored"
