# sheng macOS updates

This branch maintains the Xiaomi Pad 6S Pro 12 GB macOS 27.3 update workflow.
It targets the existing 16 KiB installation and its original Data identity.

[Run Build sheng macOS](https://github.com/0honus0/sheng-mac/actions/workflows/multiboot.yml)
on `main`. Leave `version` empty to follow the latest [UniXNU-sheng main](https://github.com/UniXNU/UniXNU-sheng/tree/main).
To defer an upstream update or reproduce a build, explicitly enter a trusted
branch, tag or full commit. Each run uses the companion revisions from the
selected source. Patch conflicts stop the build for review. There is no
automatic fallback to an earlier revision.

Keep `check_only` enabled to test source preparation, companion pins, multiboot
patches and seed recovery on Linux. Review the resolved commits in the run
summary. Clear `check_only` to build. Each run resolves the requested ref independently.
The default build host is `macos-26`. Encrypted ESP and UEFI artifacts expire
after one day. Enable `build_root_storage` only when a root image is needed.

## Login workarounds for 26C5035r

Select `remote_login` only on devices where SSH should start on every boot.
The default is off. The sheng launch policy rewrites disabled.plist at boot
([#110](https://github.com/UniXNU/UniXNU-sheng/pull/110),
[#120](https://github.com/UniXNU/UniXNU-sheng/pull/120)). This option adds
`enable-jobs=com.openssh.sshd` only to the daily macOS entry. Remove that
flag to restore the normal policy. No passwords or authorized keys are added.

For [grey widgets after automatic login](https://github.com/UniXNU/UniXNU-sheng/issues/292),
run `bash scripts/widget-recovery.sh install` as the desktop user once.
The same script is included in the encrypted ESP bundle under `maintenance/`.
Keep it outside the EFI directory. On the next login it waits 55 seconds,
checks for a successful unlock and a subsequent stale lock report from
NotificationCenter, then requests a single restart of this user's chronod
and NotificationCenter if both are present. It cannot fix a failed unlock.
It records only the date and result in
`~/Library/Application Support/local.sheng.widget-recovery/result`.
Run `bash scripts/widget-recovery.sh remove` after the upstream fix.

## Maintenance

- `scripts/prepare.py` applies the account patch and stages `overlay/` in a
  fresh device checkout. The overlay holds the selector, UFS driver and
  multiboot tools. Keep their upstream notices intact.
- The selected device's `configs/companion-pins.toml` selects UniXNU,
  NativeMetal and uefi-sheng. UniXNU pins AppleKeyStoreState as a submodule.
  Review upstream changes before running a build with installation secrets.
- `scripts/restore-seed.sh` downloads the encrypted [v1 release](https://github.com/0honus0/sheng-mac/releases/tag/macos-seed-v1)
  and checks its pinned SHA-256 before extraction. It checks the original
  account, seed digest, Data UUID and root verification files. A failure stops
  the job. This workflow never initializes a new installation.
- Preserve the original `ARTIFACT_PASSWORD`, `UNIXNU_UNIQUE_CHIP_ID` and
  `UNIXNU_LAB_PASSWORD` outside GitHub as well as in Actions secrets. The
  release is public. Keep passwords and decrypted files out of Git and logs.

The workflow keeps the existing multiboot menu. Test new boot chains separately.
