# 安装与测试教程：TESTP25 TRUNK FASE 1

本教程供公开仓库 [TESTP25 TRUNK FASE 1](https://github.com/mvisions/testp25-trunk-fase-1-public) 的测试者使用。这是基于
OpenDMR `v0.10.1` 的实验版本，不是官方发布版。

## 功能范围与限制

- 从控制信道跟踪 P25 Phase I 群组呼叫。
- 跟踪功能仅接收：不会发射，也不会向系统注册。
- 尚未实现 P25 Phase II。
- 尚未在真实 P25 集群系统上验证。固件更新成功并不等于无线跟踪功能已经验证。
- 仓库不提供控制信道频率或 NAC。必须从获准监听的 P25 Phase I 测试系统获取准确数据；不要猜测，也不要使用
  应急服务频率。

## 准备事项

- 兼容的 Baofeng DM-32 或 DM-32UV。
- 充满电的电池和写频线。
- 在 Chrome 或 Edge 中运行 OpenDMR CPS（需要 Web Serial）；文件为 `cps/opendmr-cps.html`。
- 备份这台电台的两颗 SPI Flash：`program` 和 `data`。备份只适用于对应的电台；码表（codeplug）需要另外保存。
- 获准测试的 P25 Phase I 系统提供的控制信道准确频率（MHz）和 NAC（十六进制）。

公开仓库可直接克隆，无需邀请。

如果只想安装和测试，请下载[预编译测试包](https://github.com/mvisions/testp25-trunk-fase-1-public/releases/tag/test-2026-11-28)，
解压后直接从第 3 步开始；无需安装工具链或自行编译固件。

## 1. 获取仓库

```sh
git clone https://github.com/mvisions/testp25-trunk-fase-1-public.git
cd testp25-trunk-fase-1
```

快照中已包含 P25 和 vocoder 源码，编译不需要访问私有子模块。

## 2. 编译固件

如果没有收到已编译的测试包，需要自行编译。需要带 Newlib 的 C-SKY Xuantie 工具链。本快照曾使用 Xuantie GCC
`13.0.1` experimental 编译；它不是 upstream 构建说明中指定的 GCC `13.3.0`。

```sh
make -C firmware/src CROSS=/工具链路径/bin/csky-unknown-elf- -j2
```

生成文件为 `firmware/src/build/opendmr.bin`。该二进制文件没有提交到仓库。

### 准备 CPS Flasher 文件夹

Flasher 需要同一快照中的固件和两个辅助程序。在仓库根目录运行：

```sh
mkdir -p paquete-prueba/tools/debug/updater paquete-prueba/tools/backup/dumper
cp firmware/src/build/opendmr.bin paquete-prueba/opendmr.bin
cp firmware/tools/debug/updater/updater.bin paquete-prueba/tools/debug/updater/updater.bin
cp firmware/tools/backup/dumper/dumper.bin paquete-prueba/tools/backup/dumper/dumper.bin
cp cps/opendmr-cps.html paquete-prueba/opendmr-cps.html
```

在 CPS 中选择 `paquete-prueba` 文件夹，而不是 `opendmr_BFUV32.bin`。更新已经运行 OpenDMR 的电台时，应使用
`opendmr.bin`。

## 3. 写入前备份电台

1. 在 Chrome 或 Edge 中打开下载包里的 `opendmr-cps.html`；如果你克隆了仓库，则打开
   `cps/opendmr-cps.html`。
2. 打开电台并连接写频线，点击 **连接**，选择写频线对应的串口。
3. 点击 **读取电台**，再点击 **保存文件**，单独保存 codeplug。
4. 打开 **Flasher → 备份与恢复**，备份这台电台的 `program` 和 `data` 存储器，并等待 CPS 完成校验。
5. 将备份保存在仓库之外。不要公开内存转储文件或电台序列号。

如果电台仍使用原厂固件，不要选择 **更新 OpenDMR**。完成并检查备份后，选择 **安装到原厂电台**，并按 CPS
显示的步骤操作。

## 4. 更新已经运行 OpenDMR 的电台

1. 保持电台开机并运行 OpenDMR，写频线保持连接。关闭其他占用串口的程序。
2. 在 CPS 中点击 **连接**，选择写频线对应的串口。
3. 打开 **Flasher**，选择 **更新 OpenDMR**，点击 **更改…** 并选择 `paquete-prueba` 或从 release 解压出的
   `Actualizar DM-32` 文件夹。
4. 确认 CPS 找到 `opendmr.bin`，然后启动更新。
5. 不要关闭电台或拔掉写频线。等待进度达到 `100 %`、日志显示 **固件已更新**，并等待电台重启。
6. 在电台的 **固件信息** 菜单确认 OpenDMR 已启动，并记录显示的 commit/编译日期。若失败，保存 CPS Flasher
   日志。

更新正在运行的 OpenDMR 时，CPS 通过写频线写入固件并重启电台。如果已经看到 **固件已更新**，不要重复刷写；
先确认电台是否已经重启。

## 5. 配置 P25 控制信道

1. 重新连接 CPS 并读取当前 codeplug，或打开之前保存的备份。
2. 为测试系统的控制信道创建一个频道：
   - **模式：** `P25`
   - **RX 频率：** 控制信道的准确频率，单位 MHz
   - **NAC：** 系统提供的准确十六进制值
   - **Rx Only：** 启用
3. 将频道加入一个区域并在电台上选择它。
4. 检查修改内容，然后通过 CPS 将 codeplug 写入电台。
5. 可选：若只跟踪选中的群组，请打开电台快速菜单并将 **DM Filter** 设为 `TG`。该过滤器会将 P25 grant
   与频道中选定的 TG 比较。`TGL` 和 `Ct` 模式目前不会过滤 P25 grant；关闭过滤器时可能会跟踪其他群组。

不要写入猜测的频率或 NAC。我们在公开资料中未找到西班牙马拉加的公开 P25 Phase I 测试系统；这不代表不存在
私人或实验室系统。查询到的当地中继目录列出 FM/DMR，而没有列出 P25：[RepeaterBook](https://www.repeaterbook.com/row_repeaters/Display_SS.php?state_id=ES&band=%25&freq=%25&band6=%25&loc=%25&call=%25&status_id=%25&features=%25&system=%25&coverage=%25&use)
和 [HamQRG](https://hamqrg.com/repeaters/spain/malaga)。

## 6. 检查功能

### 电脑端测试

在仓库根目录运行，需要 Node.js 18 或更高版本：

```sh
node cps/tools/web/tests/test-i18n.mjs
node cps/tools/web/tests/test-p25-control-channel.mjs
```

需要 GCC 来编译并运行 P25 核心 C 测试：

```sh
cd firmware/p25
sh c/build.sh
./bin/p25_fec_test.exe
./bin/p25_frame_test.exe
```

### 无线测试

在获准使用的 P25 Phase I 测试系统上，且信号和参数正确时：

1. 没有群组呼叫时，电台应停留在控制信道。
2. 设置 **DM Filter = TG** 后，电台只应跟踪选中 TG 的 grant；其他 TG 的 grant 不应使其离开控制信道。
3. 收到选中 TG 的 grant 后，电台应切换到该呼叫的语音信道，并在呼叫结束后返回控制信道。
4. 集群跟踪期间，电台不会向系统注册或发射。

如果没有可用的测试系统，可以运行电脑测试并确认固件能启动，但不能宣称无线集群跟踪已验证。记录电台型号、固件
commit/日期、测试结果和 CPS 日志；分享日志或照片前，请遮住序列号。
