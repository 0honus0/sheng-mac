# sheng-mac 变更记录

| 时间（北京时间） | 变更项 | 提交 |
| --- | --- | --- |
| 2026-12-29 11:46 | 日常 macOS 入口默认启用 SSH。取消勾选 `remote_login` 可沿用上游策略。 | [`14419ef`](https://github.com/0honus0/sheng-mac/commit/14419ef74b30a0b13b266ca3faa7d424a3a6529d) |
| 2026-12-29 11:44 | 说明上游与现有安装的账户、密码来源及 SSH 生效条件。 | [`dffd901`](https://github.com/0honus0/sheng-mac/commit/dffd901b844e9fb3c383b4ef281a8b0605f05f43) |
| 2026-12-29 11:25 | 增加 Ubuntu 快检，检查内核输入与启动策略，编译选择器和 BootShim。 | [`298018f`](https://github.com/0honus0/sheng-mac/commit/298018f7412650a920476064b8411f3ee98e014d) |
| 2026-12-29 10:51 | 恢复手填 `version` 入口，留空继续跟随上游 main。 | [`4a80cf5`](https://github.com/0honus0/sheng-mac/commit/4a80cf5ec47070be66a197ba2fe4381f99a3c577) |
| 2026-12-29 10:48 | 默认构建上游最新 main，补丁冲突时停止。 | [`c623daa`](https://github.com/0honus0/sheng-mac/commit/c623daa3343f99ee55050d77b196ad4d0d2c2c03) |
| 2026-12-29 10:43 | 增加 SSH 启动选项和可卸载的小组件刷新任务。SSH 初始默认关闭，后由 `14419ef` 调整。 | [`68a20d5`](https://github.com/0honus0/sheng-mac/commit/68a20d54beb01395b023999e38feb51b87707461) |
| 2026-12-29 09:15 | 切换为增量维护，构建时取上游及其配套依赖，从 Release 校验并恢复原始安装种子。 | [`f218c64`](https://github.com/0honus0/sheng-mac/commit/f218c64e55830bad6e1c3da742726cddc2ddf0aa) |
| 2026-12-29 03:22 | 旧版合并上游 main，作为现有安装的同版本内核对照。 | [`0d38268`](https://github.com/0honus0/sheng-mac/commit/0d382680b2e739a9ac07375d21b5180ac704b197) |
| 2026-12-28 23:19 | 旧版临时测试仅在 Linux 交接时停止 Gunyah 看门狗。 | [`dca9a01`](https://github.com/0honus0/sheng-mac/commit/dca9a0132a8a51eb7b6c740f5c9cb24ececc2c7d) |
| 2026-12-28 21:46 | 旧版允许 12 GB 三系统 UEFI 引导未签名 Debian。 | [`0946d74`](https://github.com/0honus0/sheng-mac/commit/0946d748a784d29bae90bbde1ddc9b87b1d8ba94) |
| 2026-12-28 21:42 | 关闭日常 UEFI 的 Linux 诊断输出，增加 EFI 文件检查。 | [`11fe541`](https://github.com/0honus0/sheng-mac/commit/11fe5417110d0f99dc64b363987b9a9c0b1bbffb) |
| 2026-12-28 17:12 | 复用原始加密安装种子，避免重复生成。 | [`ca88cb0`](https://github.com/0honus0/sheng-mac/commit/ca88cb09c75e59f6474272cdb3cd4a1fab262892) |
| 2026-12-28 17:10 | 管理员短用户名默认设为 `honus`，同步用户目录和自动登录配置。 | [`6dd77e9`](https://github.com/0honus0/sheng-mac/commit/6dd77e97db1a5416768bb92a0500022ada788200) |
| 2026-12-28 17:01 | 启用 macOS 初始自动登录，分离安装种子。 | [`7c5ec00`](https://github.com/0honus0/sheng-mac/commit/7c5ec005a22fb8ee2f367bcec2f224488874d649) |
