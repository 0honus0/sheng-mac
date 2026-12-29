# sheng-mac 相对上游的变更

| 时间（北京时间） | 变更项 | 提交 |
| --- | --- | --- |
| 2026-12-29 11:58 | 将上游 BootShim 与 UEFI 固件打包为 `uefi-payload.bin`，供 kShimC 的 `MacOS` 入口加载。 | [`426e6ad`](https://github.com/0honus0/sheng-mac/commit/426e6adc9f35ace996845a5dbf1f58f2fb3750bf) |
| 2026-12-29 11:46 | 日常 macOS 启动默认开启 SSH，可取消勾选 `remote_login`。 | [`14419ef`](https://github.com/0honus0/sheng-mac/commit/14419ef74b30a0b13b266ca3faa7d424a3a6529d) |
| 2026-12-29 10:43 | 随包提供可选的小组件修复脚本，自动登录后检测到解锁成功但小组件仍被锁定时刷新一次。 | [`68a20d5`](https://github.com/0honus0/sheng-mac/commit/68a20d54beb01395b023999e38feb51b87707461) |
