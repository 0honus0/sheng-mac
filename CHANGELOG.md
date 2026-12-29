# sheng-mac 变更记录

以 [`f218c64`](https://github.com/0honus0/sheng-mac/commit/f218c64e55830bad6e1c3da742726cddc2ddf0aa) 为分库基线，仅记录此后本仓库的变更。

| 时间（北京时间） | 变更项 | 提交 |
| --- | --- | --- |
| 2026-12-29 11:46 | 日常 macOS 入口默认启用 SSH。取消勾选 `remote_login` 可沿用上游策略。 | [`14419ef`](https://github.com/0honus0/sheng-mac/commit/14419ef74b30a0b13b266ca3faa7d424a3a6529d) |
| 2026-12-29 11:44 | 说明上游与现有安装的账户、密码来源及 SSH 生效条件。 | [`dffd901`](https://github.com/0honus0/sheng-mac/commit/dffd901b844e9fb3c383b4ef281a8b0605f05f43) |
| 2026-12-29 11:25 | 增加 Ubuntu 快检，检查内核输入与启动策略，编译选择器和 BootShim。 | [`298018f`](https://github.com/0honus0/sheng-mac/commit/298018f7412650a920476064b8411f3ee98e014d) |
| 2026-12-29 10:51 | 恢复手填 `version` 入口，留空继续跟随上游 main。 | [`4a80cf5`](https://github.com/0honus0/sheng-mac/commit/4a80cf5ec47070be66a197ba2fe4381f99a3c577) |
| 2026-12-29 10:48 | 默认构建上游最新 main，补丁冲突时停止。 | [`c623daa`](https://github.com/0honus0/sheng-mac/commit/c623daa3343f99ee55050d77b196ad4d0d2c2c03) |
| 2026-12-29 10:43 | 增加 SSH 启动选项和可卸载的小组件刷新任务。SSH 初始默认关闭，后由 `14419ef` 调整。 | [`68a20d5`](https://github.com/0honus0/sheng-mac/commit/68a20d54beb01395b023999e38feb51b87707461) |
