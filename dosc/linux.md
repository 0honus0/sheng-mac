# 用 Linux 编译 sheng 的 macOS 内核

[仓库首页](../README.md) · [macOS 正式构建](macos.md) · [变更记录](../CHANGELOG.md)

适用于小米平板 6S Pro 12 GB、已有 macOS 27.3（26C5035r）安装、16 KiB 页和独立 `macos` 分区。Linux 主机构建的是 Apple XNU。Debian 的 Linux 内核在 [sheng-deb](https://github.com/0honus0/sheng-deb) 维护。

## 运行与交付

在 [Build sheng XNU on Linux](https://github.com/0honus0/sheng-mac/actions/workflows/linux.yml) 选择本仓库 `main`，手动运行。默认跟随设备上游最新 main，`version` 可临时指定可信分支、标签或完整提交。运行不会写入设备。

| 目标 | `macos_run` | 一天内下载 |
| --- | --- | --- |
| 只编译 XNU | 留空 | `linux-xnu-16k-12gb`，含封装前的内核、同批根卷策略和配套元数据。不能直接放到 ESP 或刷入 boot 分区 |
| 生成可供部署的 ESP 文件 | 填同仓库 main 上成功的 macOS 正式构建运行号 | `esp-linux-16k-12gb`，复用正式包的 EFI、设备树、GPU 附件、信任缓存和菜单，换入 Linux 编译的内核与根卷策略，重新执行上游入口处理和封装 |

两个入口都需要原种子和 `ARTIFACT_PASSWORD`，下载后解开 `sheng-linux.7z`。通用内核本身无需保密，此处制品绑定现有安装，按设备专用包保管。**不要把本机的种子、Data 标识、密钥或解密产物发布到公共仓库。**

需要 ESP 时先运行 [macos.yml](../.github/workflows/macos.yml)，取消 `check_only`，不必重建根镜像。填写 `actions/runs/` 后面的数字，勿填 job ID 或提交号。正式运行的 ESP 制品和日志都要可用。设备源码、UniXNU、NativeMetal、uefi-sheng 必须属于同一批。若两次任务间上游已经更新，用正式任务记录的设备提交作为本次 `version`，或重新生成同源正式包。新构建继续默认跟随上游。

Linux 能独立完成交叉编译，但上述 ESP 封装仍依赖一份同源 macOS 运行时。它不会生成新的 BootShim、UEFI、系统根镜像或三系统菜单。正式发布仍使用 macOS 构建。

## 从构建错误定位问题

| 现象 | 处理方法与容易遗漏的地方 |
| --- | --- |
| 调度器 CAS 或 LSE 检查失败 | 先检查实际目标架构与原子指令特性。按 [UniXNU #460](https://github.com/UniXNU/UniXNU/pull/460) 让 Linux 工具链使用当前配置选出的 arm64e 目标和部署版本。不要用普通 arm64 目标绕开检查 |
| `Undefined symbols for architecture arm64e`，缺少 `_boot_log_*`、`_native_exit_trace`、`_corecrypto_kext_start` 等 | 抓取链接器首组缺失符号，检查 Linux 生成的 XNU 工作树、平台对象与 libcc 输入。优先核对 [arm64e 构建适配](../patches/linux/arm64e-libcc.patch)。音频路径还依赖 128 位无符号除法，见 [compiler-rt 补充](../patches/linux/sheng-libcc-division.patch)。勿用空桩凑齐符号 |
| HID 或 IOGraphics 头文件缺失 | [头文件脚本](../scripts/linux-hid-headers.py) 使用当前系统配置选择的 IOHIDFamily 和 IIG，补充头文件放在 XNU 自带头文件之后。避免混用另一版 SDK |
| Ath12k 补丁无法匹配 | [适配脚本](../scripts/linux/ath12k.sh) 仅对上游生成的 Ath12k 源码用 Git 应用补丁，其余调用交给系统 patch。若仍失败，核对源版本与补丁上下文 |
| ShengUfs 操作 Mach-O 失败、找不到 LLVM 或入口代码过大 | [主机工具](../scripts/linux/host-tools.sh) 使用 LLVM 官方稳定版，提供构建脚本需要的 `brew --prefix llvm` 查询。主机工具与带 XNU 补丁的交叉 Clang 分开维护 |
| IIG 生成的成员调用不匹配 | 用 [IIG 补丁](../patches/linux/iig-kernel-cast.patch) 让生成代码走 XNU 的 `OSMemberFunctionCast`。IIG 每轮重建，避免沿用旧生成文件 |

### 缓存与上游更新

[编译器准备脚本](../scripts/linux/compiler.sh) 根据上游工具链脚本、LLVM 内置类型补丁、authenticated-null 补丁、内核 ABI 补丁和宿主 Clang 版本计算缓存键。只缓存 `/opt/unixnu-linux/llvm`。更换编译器输入应重建，仅修改设备驱动通常可命中。分支隔离或缓存过期也可能触发冷构建。不要缓存已绑定身份的生成树和 ESP。

[Linux 工作流](../.github/workflows/linux.yml) 与 [XNU 补丁入口](../scripts/linux/patch-xnu.sh) 只在本次工作区应用增量。上游已吸收某项修复时，核对行为和实际产物后再删除对应补丁。第三方文件内容变化要核对来源和差异，不要为了通过构建盲改摘要。设备仓库给出的配套提交、原安装种子摘要、平台 ABI 与页大小各有用途，均不约束下一次设备上游版本。

## 编译成功后的实机问题

按引导阶段排查。以下结论来自同一台设备的历史验证，运行号用于追溯。

| 阶段与现象 | 已确认的原因或处理 |
| --- | --- |
| DarwinBoot 显示 `Load Error` | 内层 XNU 的 arm64e 子类型曾为 `0x80000002`，本配置内外层需要 `0xc0000002`。让编译器及汇编器采用[内核 ABI](../patches/linux/arm64e-kernel-abi.patch)，勿直接改成品头或放宽启动器检查 |
| `SourceStorage.cpp:311`，根卷认证失败 | 只恢复 Data 卷标识仍会失败。编译存储驱动前从[原始加密种子](../scripts/bind-installation.py)恢复 OS、SystemOS、App 的验证材料。内核中编入的所有者公钥必须与原安装匹配，`kernel.macho.vroot` 取自同一次构建 |
| WindowServer 崩溃，回溯含 `__Block_copy` | USB 定时器触发了 Block 描述符认证差异。Linux arm64e 需要 `-Xclang -fptrauth-block-descriptor-pointers`，见[环境补丁](../patches/linux/arm64e-env.patch)。不要直接关闭相机或 USB |
| SSH 可用但内屏停在进度条，显示电源状态和换帧数都是 0 | Linux Clang 缺少 Apple 成员函数解析内建函数，可能把不同对象的回调判为相同。[#350 的三处 IOKit 修复](../patches/linux/linux-iokit-vtable-compare.patch)已在 [52558137585](https://github.com/0honus0/sheng-mac/actions/runs/52558137585) 恢复换帧并进入桌面。升级 XNU 后复核虚表布局，不能照搬旧偏移到其他版本 |
| 显示电源为 1，`swap_end e00002c2`，换帧为 0 | 本机两次设置 `dpu-layers=1` 均无法正常显示。即便保留 `IOMFBDisableFlip` 仍失败。恢复默认多层可正常显示，不要把单层写入默认菜单 |

## 部署边界与复核

- 保留原 `Boot`。测试新内核时单独放置 `kernel.macho` 和同名的 `.adt`、`.crypto-hmac.json`、`.gpuaddon`、`.trustcache`、`.vroot`。使用 [封装脚本](../scripts/repack.py) 生成的配套文件。不要覆盖共享 `scratch-data.img` 或用整份菜单覆盖设备上已有的入口。两项共用 Data，回退内核不会撤销 Data 的变化。
- 在同机实测中，[sheng #302](https://github.com/UniXNU/UniXNU-sheng/pull/302) 的设备树调整消除了顶部黑条。仅平板上的测试项应用了该改动，下载包不自动包含这部分本地调整。更新时先核对目标设备树，不要复制旧版整棵树。
- 先核对实际启动的内核，再看 `sysctl -n kern.unixnu_disp_diag` 中换帧、DPU 错误和垂直同步计数。确认登录页可见、手动登录后桌面可用，分别测试触屏和鼠标。SSH 连通、进程存在或编译成功都不能单独证明画面可用。
- [鼠标移动时画面停顿](https://github.com/UniXNU/UniXNU-sheng/issues/366)、完整全屏动画卡顿仍待解决。YouTube 1080p60 AV1 HDR 有声黑屏，切到 sRGB 后实测走 VP9 SDR 可播放，编码与色彩同时改变，尚不能单独归因。[QcomIris #4](https://github.com/UniXNU/QcomIris/pull/4) 仍待同一视频上机复测，未纳入本仓库正式补丁。
