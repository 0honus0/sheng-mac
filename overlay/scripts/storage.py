#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Enable shared ESP reads and the dedicated macos partition on sheng."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

DEVICE_ROOT = Path(__file__).resolve().parents[1]

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"error: {path}: expected 1 match for {label}, found {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def patch_uefi_sheng(uefi: Path) -> None:
    src_drv = DEVICE_ROOT / "firmware/drivers/ShengUfsBlockIoDxe"
    dst_drv = uefi / "Platforms/Xiaomi/shengPkg/Drivers/ShengUfsBlockIoDxe"
    dst_drv.mkdir(parents=True, exist_ok=True)
    for fname in ("ShengUfsBlockIoDxe.c", "ShengUfsBlockIoDxe.inf"):
        shutil.copyfile(src_drv / fname, dst_drv / fname)

    dsc = uefi / "Platforms/Xiaomi/shengPkg/sheng.dsc"
    replace_once(
        dsc,
        "  UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf",
        "  UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf\n"
        "  shengPkg/Drivers/ShengUfsBlockIoDxe/ShengUfsBlockIoDxe.inf",
        "sheng.dsc ShengUfsBlockIoDxe",
    )

    dxe_inc = uefi / "Platforms/Xiaomi/shengPkg/Include/DXE.inc"
    replace_once(
        dxe_inc,
        "  INF UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf",
        "  INF UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf\n"
        "  INF shengPkg/Drivers/ShengUfsBlockIoDxe/ShengUfsBlockIoDxe.inf",
        "DXE.inc ShengUfsBlockIoDxe",
    )

    mm_c = uefi / "Platforms/Xiaomi/shengPkg/Library/MemoryMapLib/MemoryMapLib.c"
    mm_subs = [
        (
            '  {"IPC_ROUTER_TOP", 0x00400000, 0x00100000, AddDev, MMAP_IO, UNCACHEABLE, MmIO, NS_DEVICE},',
            '  {"GCC", 0x00100000, 0x00200000, AddDev, MMAP_IO, UNCACHEABLE, MmIO, NS_DEVICE},\n'
            '  {"UFS", 0x01D80000, 0x00010000, AddDev, MMAP_IO, UNCACHEABLE, MmIO, NS_DEVICE},\n'
            '  {"IPC_ROUTER_TOP", 0x00400000, 0x00100000, AddDev, MMAP_IO, UNCACHEABLE, MmIO, NS_DEVICE},',
            "GCC/UFS MMIO",
        ),
        (
            "  SHENG_RAM_RANGE Inputs[2];\n",
            "  SHENG_RAM_RANGE Inputs[2];\n  UINTN InputCount = 0;\n",
            "Optional initrd InputCount",
        ),
        (
            "      FreeCount == 0 || !ShengInitrd (Fdt, &Inputs[0])) { return; }",
            "      FreeCount == 0) { return; }",
            "Optional initrd early exit",
        ),
        (
            "  Inputs[1] = (SHENG_RAM_RANGE){(UINT64)(UINTN)Fdt, (UINT64)(UINTN)Fdt + Total};\n"
            "  for (UINTN I = 0; I < ARRAY_SIZE (Inputs); I++) {",
            "  if (ShengInitrd (Fdt, &Inputs[InputCount])) { InputCount++; }\n"
            "  Inputs[InputCount++] = (SHENG_RAM_RANGE){(UINT64)(UINTN)Fdt, (UINT64)(UINTN)Fdt + Total};\n"
            "  for (UINTN I = 0; I < InputCount; I++) {",
            "Optional initrd append",
        ),
        (
            "        for (UINTN K = 0; K < ARRAY_SIZE (Inputs); K++) {",
            "        for (UINTN K = 0; K < InputCount; K++) {",
            "Optional initrd inner loop",
        ),
        (
            "  for (UINTN I = 0; I < ARRAY_SIZE (Inputs); I++) {",
            "  for (UINTN I = 0; I < InputCount; I++) {",
            "Optional initrd print loop",
        ),
    ]
    for old, new, label in mm_subs:
        text = mm_c.read_text(encoding="utf-8")
        if new not in text and old in text:
            replace_once(mm_c, old, new, label)


def patch_sheng_ufs(device: Path, part_label: str) -> None:
    p = device / "drivers/ShengUfs/RootLayout.h"
    src = p.read_text(encoding="utf-8")
    if f'"{part_label}"' in src or part_label == "userdata":
        return

    old_head = '  static const char wanted[] = "userdata";\n  bool found = false;'
    new_head = (
        f'  static const char wantedDual[] = "{part_label}";\n'
        '  static const char wanted[] = "userdata";\n'
        '  bool foundDual = false, found = false;\n'
        '  uint64_t dualFirst = 0, dualLast = 0;'
    )
    old_match = '    bool match = true;'
    new_match = (
        '    bool matchDual = true;\n'
        '    for (unsigned c = 0; c < sizeof (wantedDual); c++) {\n'
        '      if (entry[56 + 2 * c] != static_cast<uint8_t> (wantedDual[c]) || entry[57 + 2 * c] != 0) {\n'
        '        matchDual = false;\n'
        '        break;\n'
        '      }\n'
        '    }\n'
        '    if (matchDual) {\n'
        '      if (foundDual) {\n'
        f'        *why = "duplicate {part_label} partition";\n'
        '        return false;\n'
        '      }\n'
        '      dualFirst = le64 (entry + 32);\n'
        '      dualLast = le64 (entry + 40);\n'
        '      foundDual = true;\n'
        '    }\n'
        '    bool match = true;'
    )
    old_tail = '  if (!found || layout->userdataLast < layout->userdataFirst) {'
    new_tail = (
        '  if (!foundDual) {\n'
        '    *why = "missing dedicated macOS partition";\n'
        '    return false;\n'
        '  }\n'
        '  if (foundDual) {\n'
        '    layout->userdataFirst = dualFirst;\n'
        '    layout->userdataLast = dualLast;\n'
        '    found = true;\n'
        '  }\n'
        '  if (!found || layout->userdataLast < layout->userdataFirst) {'
    )
    for old, new in ((old_head, new_head), (old_match, new_match), (old_tail, new_tail)):
        replace_once(p, old, new, f"ShengUfs/RootLayout.h ({part_label})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uefi", type=Path, required=True)
    parser.add_argument("--device", type=Path, required=True)
    parser.add_argument("--macos-part", choices=["macos"], default="macos")
    args = parser.parse_args()
    patch_uefi_sheng(args.uefi)
    patch_sheng_ufs(args.device, args.macos_part)
