"""Keep the storage driver's compiled owner key paired with its signed root windows."""
import hashlib
import json
from pathlib import Path
import shutil
import sys


def stage(bundle, tree, policies):
    key = (policies / 'OS/trusted-key.bin').read_bytes()
    if not key or key not in (bundle / 'kernel.macho').read_bytes():
        raise ValueError('Linux kernel missing the original installation owner key')
    # Upstream validates all three policies and emits this file alongside RootAnchor.c.
    shutil.copyfile(tree / 'build/sheng-source-storage/root-policies.bin', bundle / 'kernel.macho.vroot')
    (bundle / 'owner-public.bin').write_bytes(key)


def verify(bundle, control):
    key = (bundle / 'owner-public.bin').read_bytes()
    if not key or key not in (control / 'kernel.macho').read_bytes():
        raise ValueError('The control and Linux kernel use different root owners')
    policy = (bundle / 'kernel.macho.vroot').read_bytes()
    if not policy or policy != (control / 'kernel.macho.vroot').read_bytes():
        raise ValueError('Linux root policies differ from the installed macOS control')


if __name__ == '__main__':
    work = Path(sys.argv[1])
    bundle = Path('../linux-xnu')
    bundle.mkdir()
    kernel = work / 'kernel/kernel.macho'
    record = json.loads(kernel.with_suffix('.json').read_text())
    with kernel.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != record['candidate_sha256']:
            raise SystemExit('Kernel metadata mismatch')
    shutil.copyfile(kernel, bundle / 'kernel.macho')
    stage(bundle, work / 'tree', Path('../device/scripts/policies/macos-27.3-26C5035r'))
    fields = {key: record[key] for key in ('candidate_sha256', 'adreno_abi_sha256')}
    (bundle / 'kernel.json').write_text(json.dumps(fields))
