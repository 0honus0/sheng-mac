# sheng macOS

小米平板 6S Pro（sheng，12 GB）的 macOS 27.3 更新工具，适配已有 16 KiB 安装和独立 `macos` 分区。第一层菜单由 [sheng-boot](https://github.com/0honus0/sheng-boot) 维护。

| 入口 | 产物 | 使用说明 |
| --- | --- | --- |
| [macOS 正式构建](https://github.com/0honus0/sheng-mac/actions/workflows/macos.yml) | ESP、BootShim 与 UEFI，可选根镜像 | [构建、登录与恢复](dosc/macos.md) |
| [Linux 交叉编译](https://github.com/0honus0/sheng-mac/actions/workflows/linux.yml) | XNU 内核及根卷策略，可复用同源正式包封装 ESP | [编译问题与规避方法](dosc/linux.md) |

两个入口都从本仓库 `main` 手动运行。`version` 留空会获取 [UniXNU-sheng 最新 main](https://github.com/UniXNU/UniXNU-sheng/tree/main)，也可以指定可信分支、标签或完整提交。UniXNU、NativeMetal、uefi-sheng 跟随设备仓库的 `configs/companion-pins.toml`。本仓库只维护增量，见[变更记录](CHANGELOG.md)。

**复用原安装种子。** 更新内核不会自动升级系统。日常启动选 `Boot`，确认 `Initialize macOS Data and boot` 会擦除现有 Data。
