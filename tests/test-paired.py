from pathlib import Path
import runpy
import re
import uuid

scripts = Path(__file__).resolve().parents[1] / "scripts"
bind = runpy.run_path(str(scripts / "bind-installation.py"))["bind"]
test = str(uuid.uuid4()).upper()
old = 'CONFIG_XNU_OWNER_DATA_VOLUME_UUID="' + str(uuid.uuid4()) + '"\n'
assert bind("config\n" + old, test) == 'config\nCONFIG_XNU_OWNER_DATA_VOLUME_UUID="' + test + '"\n'
for config, identity in [(old * 2, test), ("", test), (old, "wrong")]:
    try:
        bind(config, identity)
    except ValueError:
        continue
    raise AssertionError("invalid configuration accepted")
print("Data UUID binding checks passed")
