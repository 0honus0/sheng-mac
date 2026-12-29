"""Prepare public headers only for the Linux sheng build (no SDK or device patches)."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib


def run(*args):
    subprocess.run(list(args), check=True)


def download(url, path, digest):
    path.parent.mkdir(exist_ok=True, parents=True)
    run("curl", "-fsSL", "--retry", "3", "--proto", "=https", "--proto-redir", "=https",
        "https://raw.githubusercontent.com/" + url, "-o", path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit("Review changed third-party input: " + path.name)


# Keep XNU's own headers ahead of these SDK fallbacks. Use the active OS
# profile's revision of IOHIDFamily, matching build-sheng-source-drivers.py.
profile = Path("UniXNU/profiles/os/macos-27.3-26C5035r/profile.toml")
sources = tomllib.loads(profile.read_text())["source"]
family, = (s for s in sources if s["name"] == "IOHIDFamily")
if family["git"] != "https://github.com/apple-oss-distributions/IOHIDFamily.git" or not re.fullmatch(
        "[0-9a-f]{40}", family["commit"]):
    raise SystemExit("Review IOHIDFamily source")
root = Path(os.environ["RUNNER_TEMP"]) / "sheng-hid"
inc = root / "include"
hid = root / "IOHIDFamily"
kit = inc / "HIDDriverKit"
kit.mkdir(parents=True)
run("git", "init", "-q", hid)
run("git", "-C", hid, "fetch", "--depth=1", "--quiet", family["git"], family["commit"])
run("git", "-C", hid, "checkout", "--detach", "-q", family["commit"])
print("IOHIDFamily", family["commit"])

download("apple-oss-distributions/IOGraphics/HEAD/IOGraphicsFamily/IOKit/graphics/IOGraphicsTypes.h",
         inc / "IOKit/graphics/IOGraphicsTypes.h",
         "e7221e3a52e4e9d880f2ea89880d33fa0fb3df00997276d7e723ea3a698cda46")
# Follow the Linux header generation method in TongHuaQWQ/UniXNU-uke-macOS,
# scripts/build-macos27-legacy-display.py. No generated implementations are linked.
iig = root / "iig.py"
download("TongHuaQWQ/xnu-linux-toolchain/HEAD/toolchain/iig", iig,
         "dbcf3ac706b91e976c156c7f4ae1a65a5983f4d4340232aaa120bfed162768df")
event = inc / "IOKit/hid/IOHIDEventTypes.h"
event.parent.mkdir(parents=True)
if (hid / "IOHIDFamily" / event.name).is_file():
    shutil.copyfile(hid / "IOHIDFamily" / event.name, event)
else:
    download("TongHuaQWQ/UniXNU-uke-macOS/HEAD/scripts/hid/IOHIDEventTypes.h", event,
             "df18fad1c2d5fa51ca6f08df1cc8687e2c64d943c0032e4122ea8168abd7646f")
(inc / "IOKit/hidevent").mkdir()
shutil.copyfile(hid / "IOHIDFamily/IOHIDEventService.h", inc / "IOKit/hidevent/IOHIDEventService.h")
for name in ("IOHIDDeviceTypes.h", "IOHIDKeys.h", "IOHIDUsageTables.h", "IOHIDEventTypes.h"):
    shutil.copyfile(event if name == event.name else hid / "IOHIDFamily" / name, kit / name)

for name in ("IOHIDDevice", "IOHIDInterface", "IOHIDEventService"):
    header = kit / (name + ".h")
    run(sys.executable, iig, "--def", hid / "HIDDriverKit" / (name + ".iig"), "--header", header)
    # Default arguments belong on declarations only, not repeated in *_Args.
    lines = header.read_text().splitlines()
    in_args = False
    for index, line in enumerate(lines):
        if line.startswith("#define ") and "_Args" in line:
            in_args = True
        if in_args:
            lines[index] = re.sub(r"\s*=\s*[^,)\\]+", "", line)
            in_args = line.rstrip().endswith("\\")
    header.write_text("\n".join(lines) + "\n")
    if name + "_Methods" not in header.read_text():
        raise SystemExit("Missing generated methods in " + header.name)
    print(header.name, hashlib.sha256(header.read_bytes()).hexdigest())
with open(os.environ["GITHUB_ENV"], "a") as env:
    print(f"SHENG_HID_INCLUDES={inc}", file=env)
