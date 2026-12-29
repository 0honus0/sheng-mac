"""Reuse the runtime of the matching official job, without building macOS twice."""
import hashlib
import json
import os
from pathlib import Path
import paired_root
import re
import subprocess
import tomllib

tree = Path('UniXNU').resolve()
profile = tomllib.loads((tree/'profiles/os/macos-27.3-26C5035r/profile.toml').read_text())['os']
env = dict(os.environ, UNIXNU_UEFI=str(Path('uefi-sheng').resolve()),
           UNIXNU_XNU_ARCH=profile['arch'], UNIXNU_IOS_VERSION=profile['ios_version'],
           UNIXNU_PAGE_SIZE='16384', UNIXNU_XNU_VERSION=profile['xnu_version'])
payload = Path('offline/EFI/UniXNU')
kernel = (payload/'Payloads/kernel.macho').resolve()
source = Path('kernel-lab/kernel.macho')
record = json.loads(source.with_suffix('.json').read_text())
header = tree/'drivers/Adreno740/NativeAdrenoABI.h'
if hashlib.sha256(header.read_bytes()).hexdigest() != record['adreno_abi_sha256']:
    raise SystemExit('Mismatched GPU ABI')
paired_root.verify(source.parent, kernel.parent)
raw = source.read_bytes()
if hashlib.sha256(raw).hexdigest() != record['candidate_sha256']:
    raise SystemExit('Unexpected paired kernel')
# The original device defconfig supplies a placeholder; both built kernels must
# agree on the replacement volume identity, without logging it.
config = Path('device/configs/sheng_macos_defconfig').read_text()
placeholder, = re.findall(r'^CONFIG_XNU_OWNER_DATA_VOLUME_UUID="([^"]+)"', config, re.M)
pattern = rb'[A-F0-9]{8}-(?:[A-F0-9]{4}-){3}[A-F0-9]{12}'
if placeholder.encode() in raw or not set(re.findall(pattern, raw)) or set(re.findall(pattern, raw)) != set(re.findall(pattern, kernel.read_bytes())):
    raise SystemExit('Missing paired installation identity')
# Use the unmodified boot arguments before the daily SSH overlay, matching payload.py.
menu = tomllib.loads((payload/'unixnu.toml').read_text())
daily, install = menu['entry'][:2]
if daily['id'] != 'xnu' or install['id'] != 'install' or 'data-reset' in daily['args']:
    raise SystemExit('Unexpected control menu')
args = ' '.join([install['args'], *install['confirm_args']])
seal = kernel.with_name('kernel.macho.crypto-hmac.json')
seal.unlink()
kernel.write_bytes(raw)
# Use the bundle generated alongside the Linux storage driver after matching the control.
kernel.with_suffix('.macho.vroot').write_bytes(source.with_suffix('.macho.vroot').read_bytes())
for script, opts in [('patch-xnu-entry-probe.py', ['--panic-screen', '--no-reset']),
                     ('seal-source-crypto-kernel.py', ['--kernel-args', args])]:
    result = subprocess.run(['python3', tree/'scripts'/script, kernel, *opts], cwd=tree,
                            env=env, capture_output=True)
    if result.returncode:
        errors = result.stderr.decode(errors='replace').splitlines()
        if script == 'patch-xnu-entry-probe.py' and errors:
            # This stage receives no credentials or boot arguments. Limit the error to
            # the upstream diagnostic and scrub numbers, addresses and identifiers.
            clean = re.sub(r'[A-Fa-f0-9-]{8,}|[0-9]{4,}', '?', errors[-1])
            print('Entry probe diagnostic:', clean[:200])
        reason = errors[-1].split(':')[0] if errors else 'unknown'
        raise SystemExit(script + ' failed: ' + (reason if reason.isidentifier() else 'review required'))
if json.loads(seal.read_text())['kernel_sha256'] != hashlib.sha256(kernel.read_bytes()).hexdigest():
    raise SystemExit('Invalid seal report')
print('Upstream kernel packaging complete. Original control runtime retained.')
