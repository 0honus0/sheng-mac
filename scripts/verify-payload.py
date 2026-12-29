"""Prove that the offline payload uses the paired kernel, original seed and current sidecars."""
from pathlib import Path
import paired_root
import hashlib
import json
import os
import struct


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text())


def stable_adt(data):
    # UniXNU devicetree.generate() supplies fresh entropy on each payload build.
    # Compare a view of the ADT only. Keep the actual payload and its hash intact.
    header = struct.pack('<32sI', b'random-seed', 256)
    if data.count(header) != 1:
        raise ValueError('Unexpected ADT random-seed format')
    start = data.index(header) + len(header)
    if start % 4 or start + 256 > len(data):
        raise ValueError('Truncated or misaligned ADT random-seed')
    return data[:start] + data[start+256:]


def verify(work, lab, control, candidate, original):
    meta = read(work / 'payload/payload.json')
    seed = read(original / 'inputs.json')
    kernel = lab / 'kernel.macho'
    report = read(lab / 'kernel.json')
    if not digest(kernel) == report['candidate_sha256'] == meta['kernel_sha256']:
        raise ValueError('Payload was built with a different kernel')
    if not digest(work / 'tree/drivers/Adreno740/NativeAdrenoABI.h') == report['adreno_abi_sha256']:
        raise ValueError('Adreno interface mismatch')
    if not digest(candidate / 'scratch-data.img') == seed['inputs']['data_ramdisk']['sha256'] == meta['data_ramdisk_sha256']:
        raise ValueError('Unexpected Data seed')
    if digest(work / 'payload/payload.img') != meta['payload_sha256']:
        raise ValueError('Unexpected FAT image')
    for suffix, key in (('', 'payload_kernel'), ('.adt', 'adt'), ('.gpuaddon', 'gpu_addon'),
                        ('.trustcache', 'trust_cache')):
        path = candidate / ('kernel.macho' + suffix)
        if not path.stat().st_size or digest(path) != meta[key + '_sha256']:
            raise ValueError('Invalid payload component ' + key)
    if stable_adt((control / 'kernel.macho.adt').read_bytes()) != stable_adt((candidate / 'kernel.macho.adt').read_bytes()):
        raise ValueError('Device tree differs outside random-seed')
    paired_root.verify(lab, control)
    policy = control / 'kernel.macho.vroot'
    if not policy.stat().st_size or digest(policy) != digest(candidate / policy.name):
        raise ValueError('Different root policy')
    if read(candidate / 'kernel.macho.crypto-hmac.json')['kernel_sha256'] != meta['payload_kernel_sha256']:
        raise ValueError('Seal report is not for this kernel')
    identity = seed['data_volume_uuid'].encode('ascii')
    if not identity or any(identity not in path.read_bytes() for path in
                           (kernel, control / 'kernel.macho', candidate / 'kernel.macho')):
        raise ValueError('Unexpected installation identity')
    print('Original seed, device, root policy, kernel, seal report, trust cache and GPU inputs match')


if __name__ == '__main__':
    payloads = Path('EFI/UniXNU/Payloads')
    verify(Path(os.environ['WORK_DIR']), Path('kernel-lab'), Path('control') / payloads,
           Path('offline') / payloads, Path('restored'))
