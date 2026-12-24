---
tags:
  - hackintosh
  - s0ix
  - sleep
  - whateverxe
status: experiment
aliases:
  - ThinkBook S0ix Deep Idle experiment
updated: 2026-12-24
---

# S0ix Deep Idle 实验分支（Stage 1：唤醒与核显加速恢复基线）

这个分支只用于测试 ThinkBook 14 G4+ IAP（`21CX`、i5-12500H、`8086:46A6`）的系统睡眠与唤醒。稳定分支 `chuck/g4iap-46a6` 不包含本实验配置。

## 前序失败根因复盘

1. **自编译 `WhateverXe.kext` 丢失 `-wex-s0-csb-resync` 且 eDP 补丁存在 `.rej`**：
   Alder Lake-P 在 Deep Idle 下核显 GT 保持供电且 `S0ixStandby` 默认不重置 GT；缺少 `-wex-s0-csb-resync`（CSB 状态保存与重同步）时，唤醒必在 `AppleIntelTGLGraphics` / `WhateverXe` 恢复阶段死锁或黑屏。
2. **Deep Idle 期间未武装任何唤醒中断源**：
   本机 `\_SB.PC00.LPCB.H_EC.LID0` 与 `\_SB.PWRB`（`PNP0C0C`）均无 `_PRW` / `PRW0`，且 `PM1_EN.PWRBTN_EN` 默认关闭。当 `S0ixStandby` 调用 `LPS0 _DSM` 让 EC 进入 Modern Standby 后，开盖与短按电源键均无法把中断送达 CPU，只能长按电源键强制重开，进而在下次启动留下 `Failure during sleep: 0x0000001F`（并非仍走 S3）。
3. **`_S3` 屏蔽补丁被误改为 HP 机型的 `SLP_TYP 5 -> 7`（S5 软关机）且写入了非法 `Arch` 字段**：
   恢复为与 `SSDT-NameS3-disable.aml` 配套的 `_S3_ -> XS3_` 重命名。
4. **ESP 同步时遗漏本机真实 SMBIOS 保留**：
   同步到实机 ESP 时必须将仓库占位符替换为本机真实 SMBIOS 四元组，不能直接把占位符写入 ESP。

## 本分支当前改动（Stage 1）

- 恢复 `chuck/g4iap-46a6` 与上游同机型已验证的 `WhateverXe.kext` 0.8.7（SHA256 `9156b9fb...`，内置 `-wex-s0-csb-resync`、Display13 唤醒门控与完整 2880×1800 eDP 补丁）
- 保留 `S0ixStandby.kext` 0.10.23、`SSDT-DEEPIDLE.aml`、`SSDT-PEPFWD.aml`
- 新增并启用 `SSDT-LIDWAKE.aml`（为 `\_SB.PC00.LPCB.H_EC.LID0` 补充指向 EC GPE `0x6E` 的 `_PRW`）
- 恢复 `SSDT-NameS3-disable.aml` + `_S3_ -> XS3_` ACPI Patch，彻底屏蔽固件层损坏的 S3
- `boot-args` 收敛为最小可靠唤醒集：`-wex-s0-csb-resync -s0ixpwrbtnwake -s0ixacnortc -s0ixdbg`（暂不叠加 `-s0ixd3` / `-s0ixwifipm`，避免 ISH `8086:51fc` D3 触发假暗唤醒或影响 `AirPort_RTW89` 唤醒重连）

## 实机测试步骤

1. 同步到 ESP 时保留/恢复本机真实 SMBIOS（不要把占位符写进 ESP）。
2. 启动进入 macOS 后检查：
   ```bash
   ioreg -rd1 -c IOPMrootDomain | grep -E "IOPMDeepIdleSupported|IOPMSystemSleepType"
   ioreg -rd1 -c IORegistryEntry | grep WEXS0SleepHookRouted
   kmutil showloaded | grep S0ixStandby
   ```
3. 配置 Deep Idle 睡眠参数：
   ```bash
   sudo pmset -a hibernatemode 0 standby 0 powernap 0 tcpkeepalive 0 womp 0 proximitywake 0 lidwake 1 sleep 10 displaysleep 10
   ```
4. 触发一次短睡眠（`sudo pmset sleepnow` 或合盖 20 秒），通过开盖或短按一次电源键唤醒。
5. 唤醒后验证屏幕点亮、Metal 2、Wi-Fi、音频、触摸板，以及 `S0ixStandby` 的 `Sleep count >= 1` 且无 `0x0000001F`。
