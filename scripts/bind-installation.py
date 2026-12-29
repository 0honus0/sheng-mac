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
        def metadata(name):
            result = subprocess.run([seven, "e", "-o" + tmp, "-bsp0", "-bso0", path, name],
                                    input=(password + "\n").encode(), capture_output=True, timeout=90)
            if result.returncode:
                raise RuntimeError("could not verify original metadata")
            return json.loads((Path(tmp) / name).read_text())
        info = metadata("inputs.json")
        manifest = metadata("package.manifest.json")["runtime"]
    identity = info["data_volume_uuid"]
    if (identity != manifest["data_volume_uuid"] or
            info["inputs"]["data_ramdisk"]["sha256"] != manifest["inputs"]["data_ramdisk"]):
        raise ValueError("inconsistent installation records")
    print("::add-mask::" + identity, flush=True)
    config = Path("device/configs/sheng_macos_defconfig")
    config.write_text(bind(config.read_text(), identity))
    print("Paired build has the original Data volume identity")


if __name__ == "__main__":
    main()
