"""Stage the sheng additions and read the selected device's companion pins."""
import os
from pathlib import Path
import re
import subprocess
import tomllib

root = Path(__file__).resolve().parents[1]
device = Path("device")
pins = tomllib.loads((device / "configs/companion-pins.toml").read_text())["companion"]
for name, repo in {"unixnu": "UniXNU", "nativemetal": "NativeMetal", "uefi": "uefi-sheng"}.items():
    entry = pins[name]
    if entry["repository"] != f"UniXNU/{repo}" or not re.fullmatch("[0-9a-f]{40}", entry["commit"]):
        raise SystemExit(f"Review changed companion source for {name}")
    print(name, entry["commit"])
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print(f"{name}_ref={entry['commit']}", file=output)

if not (device / "scripts/policies/macos-27.3-26C5035r").is_dir():
    raise SystemExit("Review OS profile before reusing the existing seed")
subprocess.run(["git", "-C", device, "apply", root / "patches/account.patch"], check=True)

if os.environ.get("LINUX_LAB_OVERLAY") == "1":
    import shutil
    overlay = root / "overlay"
    for src in overlay.rglob("*"):
        if not src.is_file():
            continue
        dst = device / src.relative_to(overlay)
        if dst.exists() or dst.is_symlink() or not dst.resolve().is_relative_to(device.resolve()):
            raise SystemExit(f"Unexpected upstream path: {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
