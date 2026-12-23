---
tags:
  - hackintosh
  - s0ix
  - sleep
  - whateverxe
status: experiment
aliases:
  - ThinkBook S0ix Deep Idle experiment
updated: 2026-12-23
---

# S0ix Deep Idle 实验分支

这个分支只用于测试 ThinkBook 14 G4+ IAP 的系统睡眠唤醒。稳定分支 `chuck/g4iap-46a6` 不包含本实验配置。

## 本分支改动

- WhateverXe 0.8.7 使用上游 Display13 sleep-wells、DC9 restore 和双 DBUF 修复
- `S0ixStandby.kext` 0.10.23
- `SSDT-DEEPIDLE.aml`
- `-wex-d13-sleep-wells`
- `-s0ixd3 -s0ixwifipm -s0ixhdapm s0ixhdapg=0`
- 保持稳定配置原有的 CPUID 模拟值，避免上一次实验在 `EXITBS:START` 卡住

## 测试方法

1. 先确认稳定 EFI 已经备份。
2. 进入 macOS 后确认 `IOPMDeepIdleSupported = Yes`。
3. 先测试 1 分钟睡眠，再测试 5 分钟睡眠。
4. 检查唤醒后的音频、Wi-Fi、触摸板和 Metal。
5. 查看 `pmset -g log` 是否出现 `Failure during sleep: 0x0000001F`。

```bash
ioreg -rd1 -c IOPMrootDomain | grep IOPMDeepIdleSupported
kmutil showloaded | grep S0ixStandby
pmset -g log | grep -E "Entering Sleep|Wake|Failure"
```

## 回滚

从 OpenCore 进入 Ubuntu，把稳定分支的 `EFI/OC` 恢复到 ESP。不要在黑屏状态下连续尝试多个实验参数。

本分支没有把睡眠修复标记为稳定。实机重复唤醒通过后，才考虑合并到 `main`。
