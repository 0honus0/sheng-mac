"""Use only the verified installation metadata when compiling a paired Linux kernel."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid


def bind(config, identity):
    if str(uuid.UUID(identity)).upper() != identity:
        raise ValueError("unexpected volume ID format")
    line = 'CONFIG_XNU_OWNER_DATA_VOLUME_UUID='
    text, count = re.subn('^' + line + r'"[0-9A-Fa-f-]+"$', line + '"' + identity + '"',
                          config, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("unexpected owner volume configuration")
    return text


def restore_metadata(seven, archive, password, tmp, policies):
    # Same three signed policy sets as restore-seed.sh. The kernel build uses
    # their public key to generate RootAnchor.c before packaging starts.
    # Restoring only the Data UUID led to a panic at SourceStorage.cpp:311.
    result = subprocess.run(
        [seven, "x", "-o" + str(tmp), "-bsp0", "-bso0", archive,
         "inputs.json", "package.manifest.json", "root-assets/policies/*"],
        input=(password + "\n").encode(), capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError("could not restore original metadata")
    info = json.loads((tmp / "inputs.json").read_text())
    manifest = json.loads((tmp / "package.manifest.json").read_text())["runtime"]
    identity = info["data_volume_uuid"]
    if (identity != manifest["data_volume_uuid"] or
            info["inputs"]["data_ramdisk"]["sha256"] != manifest["inputs"]["data_ramdisk"]):
        raise ValueError("inconsistent installation records")
    # Missing files must not fall back to a different installation's policies.
    for volume in ("OS", "SystemOS", "App"):
        for name in ("verification.json", "trusted-key.bin", "manifest.header.bin"):
            rel = Path(volume) / name
            shutil.copyfile(tmp / "root-assets/policies" / rel, policies / rel)
    return identity


def main():
    # Reuse the trusted release source and digest. No Data image is extracted.
    restore = Path(__file__).with_name("restore-seed.sh").read_text()
    digest, = re.findall(r'^digest=([a-f0-9]{64})$', restore, re.MULTILINE)
    archive, = re.findall(r'^archive=([A-Za-z0-9.-]+)$', restore, re.MULTILINE)
    base, = re.findall(r'"(https://github.com/0honus0/sheng-mac/releases/download/[\w.-]+/)\$archive"', restore)
    password = os.environ.pop("ARTIFACT_PASSWORD")
    if not password:
        raise ValueError("missing archive key")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / archive
        subprocess.run(["curl", "-fsSL", "--retry", "3", "--proto", "=https", "--proto-redir", "=https",
                        "-o", path, base + archive], check=True)
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError("installation archive mismatch")
        seven = shutil.which("7zz") or shutil.which("7z")
        identity = restore_metadata(seven, path, password, Path(tmp),
                                    Path("device/scripts/policies/macos-27.3-26C5035r"))
    print("::add-mask::" + identity, flush=True)
    config = Path("device/configs/sheng_macos_defconfig")
    config.write_text(bind(config.read_text(), identity))
    print("Paired build has the original Data volume identity and root policies")


if __name__ == "__main__":
    main()
