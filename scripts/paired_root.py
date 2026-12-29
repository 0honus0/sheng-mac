"""Keep the storage driver's compiled owner key paired with its signed root windows."""
import shutil


def stage(lab, tree, policies):
    key = (policies / 'OS/trusted-key.bin').read_bytes()
    if not key or key not in (lab / 'kernel.macho').read_bytes():
        raise ValueError('Linux kernel missing the original installation owner key')
    # Upstream validates all three policies and emits this file alongside RootAnchor.c.
    shutil.copyfile(tree / 'build/sheng-source-storage/root-policies.bin', lab / 'kernel.macho.vroot')
    (lab / 'owner-public.bin').write_bytes(key)


def verify(lab, control):
    key = (lab / 'owner-public.bin').read_bytes()
    if not key or key not in (control / 'kernel.macho').read_bytes():
        raise ValueError('The control and Linux kernel use different root owners')
    policy = (lab / 'kernel.macho.vroot').read_bytes()
    if not policy or policy != (control / 'kernel.macho.vroot').read_bytes():
        raise ValueError('Linux root policies differ from the installed macOS control')
