# sheng macOS 的 Linux 编译实验

正式更新使用 [main 上的 macOS 工作流](https://github.com/0honus0/sheng-mac/actions/workflows/macos.yml)。本分支用于小米平板 6S Pro 12 GB、16 KiB 页的 XNU 编译对照。实际改动见 [CHANGELOG](CHANGELOG.md)。

[Linux 实验工作流](.github/workflows/linux-kernel-lab.yml) 每次读取 [UniXNU-sheng main](https://github.com/UniXNU/UniXNU-sheng/tree/main) 和该次源码指定的配套提交。Linux 编译器、驱动及运行库的增量位于 [patches/linux](patches/linux)。修改编译器补丁会生成新的 Clang 缓存键。

## 运行方式

实验分支推送时用提交消息前缀选择任务。尖括号中的值替换成同源构建的 Actions 运行编号。

| 提交前缀 | 结果 |
| --- | --- |
| `[full]` | 编译独立内核用于离线检查，不读取安装种子。 |
| `[full] [paired]` | 用原安装的 Data 卷标识编译，输出加密的配套内核。 |
| `[full] [paired] <正式运行编号> [compare]` | 编译配套内核后，在 Ubuntu 上复用同源正式版 ESP 文件，重新封装并对照。 |
| `[repack-linux] <Linux运行编号> <正式运行编号>` | 对已有的成功配套构建重新封装和对照。 |

内核、普通程序与汇编的目标文件分别测试。完整构建检查内部 `com.apple.kernel` 的 arm64e ABI 和 IOService 调用。封装对照检查两端源码、模块、导出符号、段权限等。对照失败时保留的加密产物只供诊断。所有步骤均在构建机执行，启动兼容性仍需实机验证。

原分支的旧菜单与登录说明保留在 [历史版本](https://github.com/0honus0/sheng-mac/blob/b8be4bf/README.md)，当前正式版的入口和 SSH 设置见 [main](https://github.com/0honus0/sheng-mac/blob/main/README.md)。

## Maintenance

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
