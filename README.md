# sheng macOS updates

This branch maintains the Xiaomi Pad 6S Pro 12 GB macOS 27.3 update workflow.
It targets the existing 16 KiB installation and its original Data identity.

## 上游与本仓库的维护范围

每次构建默认从 [UniXNU/UniXNU-sheng 的 main](https://github.com/UniXNU/UniXNU-sheng/tree/main)
取最新源码。需要临时复现或推迟升级时可手填 `version`，下次留空仍跟随主分支。
本仓库保留增量补丁、引导所需的额外文件、工作流和测试。遇到冲突会停止，
待更新补丁后重建。新菜单单独由 [sheng-boot](https://github.com/0honus0/sheng-boot) 维护。

| 来源 | 如何选取 |
| --- | --- |
| [UniXNU](https://github.com/UniXNU/UniXNU)、[NativeMetal](https://github.com/UniXNU/NativeMetal)、[uefi-sheng](https://github.com/UniXNU/uefi-sheng) | 跟随本次上游设备仓库的 `configs/companion-pins.toml` |
| [AppleKeyStoreState](https://github.com/UniXNU/AppleKeyStoreState) | 跟随本次 UniXNU 的子模块 |
| 安装身份与系统版本 | 沿用现有加密种子和 Data。源码更新不自动升级已安装的系统 |

[Linux 快检](https://github.com/0honus0/sheng-mac/actions/workflows/linux-check.yml) 使用 Ubuntu 自带的工具链，
检查补丁、内核构建输入和启动策略，编译选择器与 BootShim，记录工具链版本和文件摘要。
这一步不需要安装种子，也不生成完整 XNU、UEFI 或可刷镜像。不同 LLVM 版本可能产生不同字节。
正式构建使用下方 macOS 工作流。请单独保存原始安装凭据，勿为当前设备重新生成种子。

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
