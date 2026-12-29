# macOS 正式构建与使用

[仓库首页](../README.md) · [Linux 编译注意事项](linux.md) · [变更记录](../CHANGELOG.md)

## 更新现有安装

1. 保管好原始安装凭据。Actions 使用 `ARTIFACT_PASSWORD`、`UNIXNU_UNIQUE_CHIP_ID`、`UNIXNU_LAB_PASSWORD`。不要把私有值、解密后的种子或构建日志提交到 Git。
2. 在 [Build sheng macOS](https://github.com/0honus0/sheng-mac/actions/workflows/macos.yml) 选择本仓库 `main`。`version` 留空跟随设备上游 main，需要复现时填本次可信版本。工作流只使用所选源码指定的配套依赖。
3. 保持 `check_only` 勾选可在 Ubuntu 验证源码准备、存储补丁和种子恢复。这一步不出包。取消勾选后使用 macOS 构建机，默认 `macos-26`。只有需要根镜像时才启用 `build_root_storage`。每次运行独立解析源码。
4. 在一天内下载加密的 `esp-bundle-macos-16k-12gb` 和 `macos-uefi-16k-12gb`。前者供 ESP，后者供 kShimC。若准备在 Linux 封装，记下浏览器地址 `actions/runs/` 后的运行号。新固件先临时引导验证。

[种子恢复脚本](../scripts/restore-seed.sh) 从 [Release](https://github.com/0honus0/sheng-mac/releases/tag/macos-seed-v1) 下载原加密种子，验证存档摘要、账户、Data 标识和三组根卷验证材料。种子摘要用于确认安装身份。上游更新不会改变该身份。验证失败时先找回原种子，切勿重新初始化。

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

| 设置 | [UniXNU-sheng 上游打包](https://github.com/UniXNU/UniXNU-sheng/blob/main/.github/workflows/package.yml) | [macOS 更新工作流](../.github/workflows/macos.yml) |
| --- | --- | --- |
| 用户 | 上游新建实验账户时使用 `unixnu` | `username` 默认为 `honus`，须与原安装种子中的短用户名一致 |
| 初始密码 | 上游 package.yml 未配置 `UNIXNU_LAB_PASSWORD` 时回退到公开值 `password` | 要求设置 `UNIXNU_LAB_PASSWORD`。无公开备用密码。已有 Data 继续使用原本机账户密码 |
| 自动登录 | [初始化脚本](https://github.com/UniXNU/UniXNU-sheng/blob/main/scripts/prepare-macos-install.py) 创建新账户时指定自动登录 | 沿用原种子和已有账户设置。自动登录完成后，系统仍可能恢复先前的锁屏状态 |
| 远程登录 | [上游启动策略](https://github.com/UniXNU/UniXNU-sheng/blob/main/package/BootWatchdogPolicy.c) 支持 `enable-jobs`，默认未请求开启 SSH | 本仓库默认勾选 `remote_login`，在日常 macOS 项加入 `enable-jobs=com.openssh.sshd`。取消勾选可沿用上游策略 |

已有安装更新时，修改工作流用户名或 Secret 不会重设本机账户。SSH 使用获准远程登录的本机用户及其认证方式。Apple 账户、`ARTIFACT_PASSWORD` 和设备身份值各有独立用途。不要在文档、日志或提交中写入私有密码。

SSH 随日常入口的启动参数生效。只更换第一层引导、仅下载构建包或只替换内核文件，都不会自动修改已部署的 ESP 配置。启用后可在本机运行 `sudo systemsetup -getremotelogin`，并从可信局域网验证登录。小组件恢复任务需要单独在用户会话安装。

## 手动登录与小组件

上游会在引导时重建服务策略，参见 [#110](https://github.com/UniXNU/UniXNU-sheng/pull/110) 和 [#120](https://github.com/UniXNU/UniXNU-sheng/pull/120)。开启 SSH 不要求开启自动登录。已连接已知 Wi-Fi 时，本机实测手动登录前可以用 SSH。

如果自动登录后小组件灰屏、Safari 下载结束时卡住或 Apple 账户登录报错，先退出本机用户会话并手动登录，确认钥匙串能解锁。若手动登录正常，可以保持自动登录关闭。

若保留自动登录，可在仓库根目录用桌面用户运行 `bash scripts/widget-recovery.sh install`。加密 ESP 包的 `maintenance/` 也附有[同一脚本](../scripts/widget-recovery.sh)，不要放入 EFI。登录后等待 55 秒，在钥匙串已解锁而通知中心仍报告锁定时，脚本尝试重启该用户的小组件服务和通知中心一次。它无法代替钥匙串解锁。结果在 `~/Library/Application Support/local.sheng.widget-recovery/result`，上游解决 [#292](https://github.com/UniXNU/UniXNU-sheng/issues/292) 后运行 `bash scripts/widget-recovery.sh remove`。
