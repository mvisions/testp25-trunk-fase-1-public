# P25 Phase 1 核心（IMBE 声码器 + 空中接口）

[English](README.en.md) · 用在 Baofeng DM-32UV 的开源固件 [OpenDMR](https://github.com/va3bpf/OpenDMR) 里（它的子模块 `p25/`）。

APCO P25 Phase 1 常规（直通 / 中继）语音的两部分，自己实现，C 代码不依赖电台，在电脑上就能测试：

- **IMBE 声码器**（全速率 7200x4400：每 20 ms 一帧，88 bit 参数 + 56 bit 纠错 = 144 bit）：解码器和编码器，定点 C
- **空中接口**：帧同步、NID（BCH）、HDU / LDU1 / LDU2 / TDU / TDULC 的收和发，TSDU / TSBK 接收及 CRC、
  FDMA 频段计划和组呼授权解析，Golay / Hamming / Reed-Solomon 纠错（Reed-Solomon 支持“错误 + 删除”：收不到的符号
  当删除），链路控制、加密同步

电台那边的部分（HR_C7000 调制解调器的原始收发、码表、界面）在 OpenDMR 里。

**现状**：在 OpenDMR 里两台 DM-32UV 之间直通收发、和 MMDVM 热点互通（见 OpenDMR 的
[docs/p25.md](https://github.com/va3bpf/OpenDMR/blob/develop/docs/p25.md)，包括已知问题）。计划和核对过的协议参数见
[docs/plan.md](docs/plan.md)。

## 目录

| 路径 | 内容 |
|---|---|
| `c/imbe/` | IMBE 声码器（定点 C，解码和编码） |
| `c/p25/` | 空中接口：`p25_frame.c` 收发帧，`p25_fec.c` 纠错码 |
| `c/test/` | 电脑上的测试和命令行工具，`c/build.sh` 编译（WinLibs MinGW-w64 GCC） |
| `py/` | Python：IMBE 表的生成、和参考实现的比较、C4FM 和实验性的离线 H-DQPSK 解调 |
| `docs/plan.md` | 计划、参考资料和许可证、已经核对过的协议参数 |
| `ref/` | 参考源码（mbelib、dsd），**不进 git**，`fetch_refs.sh` 拉取 |
| `bin/`、`out/` | 编译和测试的输出，**不进 git** |

## Phase 2 离线实验

`py/p25_phase2_demod.py` 是一个实验性的 H-DQPSK 前端，读取双声道 48 ksample/s（每符号 8 个采样）的 I/Q WAV，输出每字节一个规范 dibit，并报告下行同步字匹配数。运行合成信号测试：

```sh
python py/test_p25_phase2_demod.py
```

这还不是 Phase 2 语音解码器：尚未实现突发/ISCH 解析、MAC、纠错或 AMBE+2 语音解码。输入必须是原始 I/Q，而不是鉴频器音频；高采样率 SDR 录音需先经过信道滤波并重采样到 48 ksample/s。当前定时只搜索短录音中的采样相位，尚未用真实 Phase 2 录音验证。它仅供 PC/SDR 离线实验，不会给 OpenDMR 或 DM-32/DM-32UV 增加 Phase 2 支持。

## 许可证

见 [LICENSE](LICENSE)：非商业用途可以自由使用、修改、分发，商业用途要作者书面许可。移植自 mbelib 和 DSD 的部分同时适用
它们的 ISC 许可证。IMBE 是 DVSI 的技术：本许可证不授予任何专利权利。
