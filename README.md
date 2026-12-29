# sheng macOS updates

[变更记录](CHANGELOG.md)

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
检查存储适配、内核构建输入和启动策略，调用 UniXNU 的编译函数验证 BootShim。
这一步不需要安装种子，也不生成完整 XNU、UEFI 或可刷镜像。不同 LLVM 版本可能产生不同字节。
正式构建使用下方 macOS 工作流。请单独保存原始安装凭据，勿为当前设备重新生成种子。

[Run Build sheng macOS](https://github.com/0honus0/sheng-mac/actions/workflows/macos.yml)
on `main`. Leave `version` empty to follow the latest [UniXNU-sheng main](https://github.com/UniXNU/UniXNU-sheng/tree/main).
To defer an upstream update or reproduce a build, explicitly enter a trusted
branch, tag or full commit. Each run uses the companion revisions from the
selected source. Patch conflicts stop the build for review. There is no
automatic fallback to an earlier revision.

Keep `check_only` enabled to test source preparation, companion pins, storage
patches and seed recovery on Linux. Review the resolved commits in the run
summary. Clear `check_only` to build. Each run resolves the requested ref independently.
The default build host is `macos-26`. Encrypted ESP and UEFI artifacts expire
after one day. Enable `build_root_storage` only when a root image is needed.

## 从 kShimC 进入 macOS

第一层三系统菜单由 sheng-boot 维护。第二层使用 [uefi-sheng 的 BootShim](https://github.com/UniXNU/uefi-sheng/blob/sheng/BootShim/BootShim.S)
和 UEFI 固件。从 `macos-uefi-16k-12gb` 制品解压 `macos-uefi.7z`，取出 `uefi-payload.bin`，供 kShimC 的 MacOS 项加载。
固件保留共享 ESP 读取适配，macOS 存储驱动使用单独的 `macos` 分区。无需旧选择器或 Debian 的未签名 EFI 启动设置。

第二层由 [设备配置](https://github.com/UniXNU/UniXNU-sheng/blob/main/board.toml) 和
[UniXNU 菜单生成器](https://github.com/UniXNU/UniXNU/blob/main/scripts/unixnu/payload.py)
决定。当前 macOS 27.3 默认 1 秒进入 `Boot`，本仓库不覆盖倒计时或重排入口。

| 入口 | 用途 |
| --- | --- |
| Boot | 正常启动已有 macOS |
| Initialize macOS Data and boot | **确认会擦除 macOS Data**，仅供明确要初始化时使用 |
| Restart | 重启 |
| Power off | 关机 |

日常更新选择 Boot。已经使用旧版六项配置的平板，在部署新 ESP 配置之前会继续显示旧菜单。

## 账户、自动登录和 SSH

| 设置 | [UniXNU-sheng 上游打包](https://github.com/UniXNU/UniXNU-sheng/blob/main/.github/workflows/package.yml) | [本仓库更新工作流](.github/workflows/macos.yml) |
| --- | --- | --- |
| 用户 | 上游新建实验账户时使用 `unixnu` | `username` 默认为 `honus`，须与原安装种子中的短用户名一致 |
| 初始密码 | 上游 package.yml 未配置 `UNIXNU_LAB_PASSWORD` 时回退到公开值 `password` | 要求设置 `UNIXNU_LAB_PASSWORD`。无公开备用密码。已有 Data 继续使用原本机账户密码 |
| 自动登录 | [初始化脚本](https://github.com/UniXNU/UniXNU-sheng/blob/main/scripts/prepare-macos-install.py) 创建新账户时指定自动登录 | 沿用原种子和已有账户设置。自动登录完成后，系统仍可能恢复先前的锁屏状态 |
| 远程登录 | [上游启动策略](https://github.com/UniXNU/UniXNU-sheng/blob/main/package/BootWatchdogPolicy.c) 支持 `enable-jobs`，默认未请求开启 SSH | 本仓库默认勾选 `remote_login`，在日常 macOS 项加入 `enable-jobs=com.openssh.sshd`。取消勾选可沿用上游策略 |

已有安装更新时，修改工作流用户名或 Secret 不会重设本机账户。SSH 使用获准远程登录的本机用户及其认证方式。Apple 账户、`ARTIFACT_PASSWORD` 和设备身份值各有独立用途。不要在文档、日志或提交中写入私有密码。

SSH 随日常入口的启动参数生效。只更换第一层引导、仅下载构建包或只替换内核文件，都不会自动修改已部署的 ESP 配置。启用后可在本机运行 `sudo systemsetup -getremotelogin`，并从可信局域网验证登录。小组件恢复任务需要单独在用户会话安装。

## Login workarounds for 26C5035r

`remote_login` is enabled by default in this workflow. Uncheck it to keep
the upstream policy. The sheng launch policy rewrites disabled.plist at boot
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

- `scripts/prepare.py` applies the account patch. The storage-only step uses
  the UFS driver in `overlay/`. The legacy selector is excluded from both builds.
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

Test a new UEFI payload with a temporary boot before using it permanently.
