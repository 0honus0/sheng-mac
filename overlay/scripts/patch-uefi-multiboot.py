#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Idempotent multiboot patcher for UniXNU, uefi-sheng, and ShengUfs on sheng.

Applies the open-source multiboot components so UEFI reads /EFI/UniXNU/unixnu.toml
from a FAT32 ESP partition on UFS and can reboot directly into HyperOS (via SPMI
SDAM 0x7149 + pre-UEFI sheng-selector) or Fastboot (via SPMI SDAM 0x7148):
  - Installs firmware/drivers/ShengUfsBlockIoDxe into uefi-sheng
  - Maps GCC/UFS MMIO and makes FDT initrd optional in uefi-sheng MemoryMapLib.c
  - Wires ShengBootFlag.h + action="android" and action="fastboot" into UniXNULib
  - Patches ShengUfs/RootLayout.h to prefer a dedicated partition label (default: unixnu)
"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

DEVICE_ROOT = Path(__file__).resolve().parents[1]

SPMI_HELPER_C = r'''
#include "ShengBootFlag.h"

#define SHENG_SPMI_CORE    0x0C400000ULL
#define SHENG_SPMI_CNFG    0x0C42D000ULL
#define SHENG_SPMI_OBSV    0x0C440000ULL
#define SHENG_SPMI_CHNL    0x0C500000ULL
#define SHENG_CH_CMD       0x00ULL
#define SHENG_CH_STATUS    0x08ULL
#define SHENG_CH_WDATA0    0x10ULL
#define SHENG_CH_RDATA0    0x18ULL
#define SHENG_ST_DONE      0x1U
#define SHENG_ST_ERRORS    0xEU
#define SHENG_OP_WRITEL    0U
#define SHENG_OP_READL     1U

STATIC
UINT32
ShengRd32 (
  IN UINT64  Addr
  )
{
  return *(volatile UINT32 *)(UINTN)Addr;
}

STATIC
VOID
ShengWr32 (
  IN UINT64  Addr,
  IN UINT32  Val
  )
{
  *(volatile UINT32 *)(UINTN)Addr = Val;
}

STATIC
BOOLEAN
ShengSpmiFindSdam (
  OUT INT32   *OutApid,
  OUT UINT32  *OutOwner
  )
{
  UINT32  Ver;
  UINT32  Count;
  UINT32  Idx;
  INT32   BestApid;
  UINT32  BestOwner;

  Ver   = ShengRd32 (SHENG_SPMI_CORE);
  Count = ShengRd32 (SHENG_SPMI_CORE + 4) & 0x7FFU;
  if (((Ver >> 28) != 7U) || (Count == 0U) || (Count > 1024U)) {
    return FALSE;
  }

  BestApid  = -1;
  BestOwner = 0;
  for (Idx = 0; Idx < Count; Idx++) {
    UINT32  Map;
    UINT32  Owner;

    Map = ShengRd32 (SHENG_SPMI_CORE + 0x2000ULL + 4ULL * Idx);
    if ((Map == 0U) || (((Map >> 8) & 0xFFFU) != PIANO_BOOTFLAG_PPID)) {
      continue;
    }
    Owner = ShengRd32 (SHENG_SPMI_CNFG + 4ULL * Idx) & 7U;
    if ((BestApid < 0) || ((Owner == 0U) && (BestOwner != 0U))) {
      BestApid  = (INT32)Idx;
      BestOwner = Owner;
    }
  }

  if (BestApid < 0) {
    return FALSE;
  }

  *OutApid  = BestApid;
  *OutOwner = BestOwner;
  return TRUE;
}

STATIC
BOOLEAN
ShengSpmiPoll (
  IN UINT64  Ch
  )
{
  UINT32  Idx;

  for (Idx = 0; Idx < 1000; Idx++) {
    UINT32  St = ShengRd32 (Ch + SHENG_CH_STATUS);
    if ((St & SHENG_ST_DONE) != 0U) {
      return (St & SHENG_ST_ERRORS) == 0U;
    }
    gBS->Stall (1);
  }
  return FALSE;
}

STATIC
BOOLEAN
ShengSpmiRead8 (
  IN  INT32  Apid,
  IN  UINT8  Reg,
  OUT UINT8  *Val
  )
{
  UINT64  Ch;
  UINT32  Try;

  if (Apid < 0) {
    return FALSE;
  }
  Ch = SHENG_SPMI_OBSV + 0x20ULL * (UINT32)Apid;
  for (Try = 0; Try < 5; Try++) {
    ShengWr32 (Ch + SHENG_CH_CMD, (SHENG_OP_READL << 27) | ((UINT32)Reg << 4));
    MemoryFence ();
    if (ShengSpmiPoll (Ch)) {
      *Val = (UINT8)ShengRd32 (Ch + SHENG_CH_RDATA0);
      return TRUE;
    }
    gBS->Stall (500);
  }
  return FALSE;
}

STATIC
BOOLEAN
ShengSpmiWrite8 (
  IN INT32   Apid,
  IN UINT32  Owner,
  IN UINT8   Reg,
  IN UINT8   Val
  )
{
  UINT64  Ch;

  if ((Apid < 0) || (Owner != 0U)) {
    return FALSE;
  }
  Ch = SHENG_SPMI_CHNL + 0x1000ULL * (UINT32)Apid;
  ShengWr32 (Ch + SHENG_CH_WDATA0, Val);
  ShengWr32 (Ch + SHENG_CH_CMD, (SHENG_OP_WRITEL << 27) | ((UINT32)Reg << 4));
  MemoryFence ();
  return ShengSpmiPoll (Ch);
}

STATIC
VOID
ShengSetBootFlagAndReset (
  IN BOOLEAN  ToFastboot
  )
{
  INT32   Apid;
  UINT32  Owner;
  UINT8   Old;
  UINT8   Back;

  if (ShengSpmiFindSdam (&Apid, &Owner)) {
    if (ToFastboot) {
      Old = 0;
      if (ShengSpmiRead8 (Apid, 0x48, &Old)) {
        (VOID)ShengSpmiWrite8 (Apid, Owner, 0x48, (UINT8)((Old & 1U) | (0x02U << 1)));
      }
    } else {
      unsigned  Next;
      Old = 0;
      if (ShengSpmiRead8 (Apid, (UINT8)PIANO_BOOTFLAG_OFFSET, &Old) &&
          (piano_bootflag_apply (Old, PIANO_REQ_ONCE_ANDROID, &Next) == 0))
      {
        (VOID)ShengSpmiWrite8 (Apid, Owner, (UINT8)PIANO_BOOTFLAG_OFFSET, (UINT8)Next);
        Back = 0xFF;
        (VOID)ShengSpmiRead8 (Apid, (UINT8)PIANO_BOOTFLAG_OFFSET, &Back);
      }
    }
  }

  gRT->ResetSystem (EfiResetCold, EFI_SUCCESS, 0, NULL);
}
'''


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


def patch_unixnu_lib(unixnu: Path) -> None:
    unilib = unixnu / "package/UniXNUPkg/Library/UniXNULib"
    shutil.copyfile(DEVICE_ROOT / "firmware/selector/bootflag.h", unilib / "ShengBootFlag.h")

    internal_h = unilib / "Internal.h"
    replace_once(
        internal_h,
        "  UniXNUActionTools\n} UNIXNU_ACTION;",
        "  UniXNUActionTools,\n  UniXNUActionAndroid,\n  UniXNUActionFastboot\n} UNIXNU_ACTION;",
        "Internal.h UNIXNU_ACTION",
    )

    config_c = unilib / "Config.c"
    replace_once(
        config_c,
        '    } else if (AsciiStrCmp (Action, "tools") == 0) {\n'
        '      Entry->Action = UniXNUActionTools;\n'
        '    } else {',
        '    } else if (AsciiStrCmp (Action, "tools") == 0) {\n'
        '      Entry->Action = UniXNUActionTools;\n'
        '    } else if (AsciiStrCmp (Action, "android") == 0) {\n'
        '      Entry->Action = UniXNUActionAndroid;\n'
        '    } else if (AsciiStrCmp (Action, "fastboot") == 0) {\n'
        '      Entry->Action = UniXNUActionFastboot;\n'
        '    } else {',
        "Config.c android/fastboot action",
    )

    boot_c = unilib / "Boot.c"
    replace_once(
        boot_c,
        '#include <Protocol/UniXNULoader.h>\n',
        '#include <Protocol/UniXNULoader.h>\n' + SPMI_HELPER_C,
        "Boot.c SPMI helper",
    )
    replace_once(
        boot_c,
        '    case UniXNUActionExit:\n'
        '      UniXNULog ("action: exit");\n'
        '      return EFI_SUCCESS;\n',
        '    case UniXNUActionExit:\n'
        '      UniXNULog ("action: exit");\n'
        '      return EFI_SUCCESS;\n'
        '    case UniXNUActionAndroid:\n'
        '      UniXNULog ("action: android (SPMI SDAM 0x7149)");\n'
        '      ShengSetBootFlagAndReset (FALSE);\n'
        '      break;\n'
        '    case UniXNUActionFastboot:\n'
        '      UniXNULog ("action: fastboot (SPMI SDAM 0x7148)");\n'
        '      ShengSetBootFlagAndReset (TRUE);\n'
        '      break;\n',
        "Boot.c RunAction android/fastboot",
    )


def patch_linux_diagnostics(unixnu: Path) -> None:
    unilib = unixnu / "package/UniXNUPkg/Library/UniXNULib"
    boot_c = unilib / "Boot.c"
    # Surface the failing UEFI operation without changing the status or authentication path.
    replace_once(
        boot_c,
        '#include "Internal.h"\n',
        '#include "Internal.h"\n#include <Guid/GlobalVariable.h>\n'
        'CONST CHAR16 *gShengBootStage = L"entry";\n'
        'UINTN gShengSecureBootState = 2;\n',
        "Boot.c diagnostic fields",
    )
    marker = "  Status = UniXNUPrepareDeviceTree (Config, Entry, &Fdt, &FdtSize);"
    replace_once(
        boot_c, marker,
        '''  if (Entry->Type == UniXNUEntryLinux) {
    EFI_GUID  Global = EFI_GLOBAL_VARIABLE;
    UINT8     State = 0;
    UINTN     Size = sizeof (State);
    gShengSecureBootState = 2;
    if (!EFI_ERROR (gRT->GetVariable (L"SecureBoot", &Global, NULL, &Size, &State)) &&
        (Size == sizeof (State)) && (State <= 1)) {
      gShengSecureBootState = State;
    }
  }
  gShengBootStage = L"DTB";
''' + marker, "Boot.c read-only SecureBoot diagnostic",
    )
    for stage, marker in (
        ("initrd", "    Status = UniXNUReadFile (Entry->Volume, Entry->Initrd, &Initrd, &InitrdSize);"),
        ("path", "  Path = UniXNUResolveImagePath (Entry->Volume, Entry->Path);"),
        ("LoadImage", "  Status = gBS->LoadImage (FALSE, ImageHandle, Path, NULL, 0, &Image);"),
        ("StartImage", "  Status       = gBS->StartImage (Image, &ExitDataSize, &ExitData);"),
    ):
        indent = marker[:len(marker)-len(marker.lstrip())]
        replace_once(boot_c, marker, f'{indent}gShengBootStage = L"{stage}";\n' + marker, "Boot.c " + stage)
    main_c = unilib / "Main.c"
    replace_once(
        main_c, '#include "Internal.h"\n',
        '#include "Internal.h"\nextern CONST CHAR16 *gShengBootStage;\n'
        'extern UINTN gShengSecureBootState;\n', "Main.c diagnostic fields",
    )
    notice = """    UnicodeSPrint (Ui.Notice, sizeof (Ui.Notice), L"'%s' returned: %r", Entry->Title, Status);"""
    replace_once(
        main_c, notice,
        '''    if (Entry->Type == UniXNUEntryLinux) {
      UnicodeSPrint (Ui.Notice, sizeof (Ui.Notice), L"Linux %s: %r [SecureBoot=%s]",
        gShengBootStage, Status, gShengSecureBootState == 2 ? L"?" :
        (gShengSecureBootState == 1 ? L"1" : L"0"));
    } else {
  ''' + notice + '\n    }', "Main.c report Linux boot stage",
    )


def patch_linux_watchdog(unixnu: Path, uefi: Path) -> None:
    """Keep the firmware timer through Linux loading, release it at successful handoff."""
    guard = uefi / "Platforms/Xiaomi/shengPkg/Drivers/ShengBootGuardDxe/ShengBootGuardDxe.c"
    boot = unixnu / "package/UniXNUPkg/Library/UniXNULib/Boot.c"
    # Private, boot-services-only protocol. Its interface points to a BOOLEAN owned
    # by the DXE driver, so the exit callback never needs to locate a protocol.
    guid = """STATIC EFI_GUID mShengLinuxHandoffGuid = {
  0x37626b01, 0xc024, 0x434b, { 0x9c, 0x20, 0x6e, 0xb9, 0x45, 0x77, 0x4d, 0x95 }
};
"""
    replace_once(guard, "STATIC EFI_EVENT PingEvent;",
                 guid + "STATIC BOOLEAN mLinuxHandoff = FALSE;\nSTATIC EFI_EVENT PingEvent;",
                 "guard handoff flag")
    handoff = """  gBS->SetTimer (PingEvent, TimerCancel, 0);
  ShengWatchdogCall (BR_WDT_PING, 0, 0);"""
    replace_once(guard, handoff, """  gBS->SetTimer (PingEvent, TimerCancel, 0);
  if (mLinuxHandoff) {
    if (ShengWatchdogCall (BR_WDT_CONTROL, BR_WDT_DISABLE, 0) == 0) {
      return;
    }
    DEBUG ((DEBUG_ERROR, "Sheng: Linux watchdog release failed\\n"));
  }
  ShengWatchdogCall (BR_WDT_PING, 0, 0);""", "guard Linux ExitBootServices")
    tail = "  return Status;\n}"
    replace_once(guard, tail, """  if (!EFI_ERROR (Status)) {
    Status = gBS->InstallProtocolInterface (&ImageHandle, &mShengLinuxHandoffGuid,
                                            EFI_NATIVE_INTERFACE, &mLinuxHandoff);
  }
  if (EFI_ERROR (Status)) {
    gBS->CloseEvent (PingEvent);
    gBS->CloseEvent (ExitEvent);
  }
  return Status;
}""", "publish guard handoff protocol")
    replace_once(boot, "EFI_STATUS\nUniXNUBootEntry (",
                 guid + "\nEFI_STATUS\nUniXNUBootEntry (", "boot handoff GUID")
    local = "  CHAR16                     *ExitData;"
    replace_once(boot, local, local + "\n  VOID                       *ShengFlag;", "handoff local")
    marker = "  ExitDataSize = 0;"
    replace_once(boot, marker, marker + """
  ShengFlag = NULL;
  if (Entry->Type == UniXNUEntryLinux) {
    Status = gBS->LocateProtocol (&mShengLinuxHandoffGuid, NULL, &ShengFlag);
    if (EFI_ERROR (Status) || (ShengFlag == NULL)) {
      UniXNULog ("boot: Linux watchdog handoff unavailable");
      gBS->UnloadImage (Image);
      Status = EFI_NOT_READY;
      goto Done;
    }
    *(BOOLEAN *)ShengFlag = TRUE;
  }""", "mark Linux before StartImage")
    marker = "  Status       = gBS->StartImage (Image, &ExitDataSize, &ExitData);"
    replace_once(boot, marker, marker + """
  if (ShengFlag != NULL) {
    *(BOOLEAN *)ShengFlag = FALSE;
  }""", "clear handoff if Linux returns")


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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--unixnu", type=Path)
    ap.add_argument("--storage-only", action="store_true", help="Use upstream UniXNULib with a dedicated macOS partition")
    ap.add_argument("--uefi", type=Path, required=True)
    ap.add_argument("--device", type=Path, default=DEVICE_ROOT)
    ap.add_argument("--macos-part", default="unixnu", help="GPT partition label for macOS (default: unixnu)")
    ap.add_argument("--linux-diagnostics", action="store_true", help="Show Linux boot stage and SecureBoot state on failure")
    ap.add_argument("--linux-watchdog-handoff", action="store_true", help="Release the inherited timer on Linux entry")
    args = ap.parse_args(argv)
    if args.storage_only:
        if args.linux_diagnostics or args.linux_watchdog_handoff or args.macos_part != "macos":
            ap.error("macOS storage mode requires the macos partition and no Linux options")
        patch_uefi_sheng(args.uefi)
        patch_sheng_ufs(args.device, args.macos_part)
        print("Applied macOS storage support without changing UniXNULib")
        return 0
    if not args.unixnu:
        ap.error("--unixnu is required for the legacy selector")
    patch_uefi_sheng(args.uefi)
    patch_unixnu_lib(args.unixnu)
    if args.linux_diagnostics:
        patch_linux_diagnostics(args.unixnu)
    if args.linux_watchdog_handoff:
        patch_linux_watchdog(args.unixnu, args.uefi)
    patch_sheng_ufs(args.device, args.macos_part)
    print(f"PASS: multiboot patches applied (macos_part={args.macos_part})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
