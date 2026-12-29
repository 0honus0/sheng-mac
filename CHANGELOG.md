# sheng-mac 相对上游的变更

| 时间（北京时间） | 变更项 | 提交 |
| --- | --- | --- |
| 2026-12-29 23:57 | 采用 [UniXNU #350](https://github.com/UniXNU/UniXNU/pull/350) 的三处 IOKit 判断修复，让 Linux 编译的 arm64e 内核识别事件源与显示驱动的电源回调。 | [`ed90f08`](https://github.com/0honus0/sheng-mac/commit/ed90f088660fb277c3a55962cb1e2b6a6691555b) |
| 2026-12-29 23:25 | 为 Linux 交叉编译的 arm64e 内核启用 Apple 驱动使用的 Block 描述符签名，避免 USB 定时器创建时直接读取带签名的指针。 | [`decaaea`](https://github.com/0honus0/sheng-mac/commit/decaaea0a660e79be5886b145d1ae53f32754dbf) |
| 2026-12-29 22:59 | Linux 配对编译在构建存储驱动前恢复原安装的 OS、SystemOS、App 根卷策略，将同批生成的 `kernel.macho.vroot` 与内核成对交付。 | [`025fe44`](https://github.com/0honus0/sheng-mac/commit/025fe4412c7e291cfa4625f3ab5ac09426599f86) |
| 2026-12-29 21:58 | 让 Clang 在编译 arm64e 内核与扩展时区分内核 ABI，汇编器同步处理。按 Darwin 的编译选项隐藏两个除法辅助符号。 | [`8dab5cc`](https://github.com/0honus0/sheng-mac/commit/8dab5ccafa0f6844b350a63ecd939019fafdff60) |
| 2026-12-29 19:03 | 为 Linux 编译的内核复用原安装种子的 Data 卷标识，供现有安装试用。 | [`e24c881`](https://github.com/0honus0/sheng-mac/commit/e24c881255d021f670f70e8c7614877cfb9d486d) |
| 2026-12-29 18:20 | 让 Linux 版 IIG 使用 XNU 的 OSMemberFunctionCast 生成驱动成员函数调用，修正 IOService 调用签名。 | [`5fba2e7`](https://github.com/0honus0/sheng-mac/commit/5fba2e7342a56b1e83e01cdc719ce201503a46d4) |
| 2026-12-29 15:30 | 为 sheng 音频代码补齐 libcc_kext 中的 128 位无符号除法实现。 | [`a5125f7`](https://github.com/0honus0/sheng-mac/commit/a5125f72cedd9c62a238c04a634077189ddced8e) |
| 2026-12-29 15:15 | 在 Linux 上用 Git 对 Ath12k 补丁做上下文匹配，兼容同一套 Wi-Fi 源码。 | [`9db2801`](https://github.com/0honus0/sheng-mac/commit/9db2801c8a548415b6ca5d75f420462eb5e6e4b8) |
| 2026-12-29 14:54 | 为 Linux 构建的触控和键盘驱动补齐 IOGraphics、HIDDriverKit 头文件。 | [`ea54472`](https://github.com/0honus0/sheng-mac/commit/ea54472d5420f29b562a86ec850d3f851f10ada5) |
| 2026-12-29 14:06 | 采用 [UniXNU #460](https://github.com/UniXNU/UniXNU/pull/460) 中的 arm64e 目标配置和 LSE 原子指令识别修复。 | [`4578a92`](https://github.com/0honus0/sheng-mac/commit/4578a926ed3da56c4d95e7d9f1c20e235c5b2298) |
| 2026-12-29 13:07 | 为 Linux Clang 补充 XNU 使用的 authenticated-null 指针支持。 | [`8bf433f`](https://github.com/0honus0/sheng-mac/commit/8bf433f748b0c351a1d000cefe85d9961dea633e) |
| 2026-12-29 11:58 | 将上游 BootShim 与 UEFI 固件打包为 `uefi-payload.bin`，供 kShimC 的 `MacOS` 入口加载。 | [`426e6ad`](https://github.com/0honus0/sheng-mac/commit/426e6adc9f35ace996845a5dbf1f58f2fb3750bf) |
| 2026-12-29 11:46 | 日常 macOS 启动默认开启 SSH，可取消勾选 `remote_login`。 | [`14419ef`](https://github.com/0honus0/sheng-mac/commit/14419ef74b30a0b13b266ca3faa7d424a3a6529d) |
| 2026-12-29 10:43 | 随包提供可选的小组件修复脚本，自动登录后检测到解锁成功但小组件仍被锁定时刷新一次。 | [`68a20d5`](https://github.com/0honus0/sheng-mac/commit/68a20d54beb01395b023999e38feb51b87707461) |
