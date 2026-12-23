# CPU 功耗墙与睿频上限 — 最终解决 / Sustained CPU Power Limit & Turbo Cap — Solved

> 2026-12-22。之前（2026-11-23）曾判定"EC 固件限制、macOS 无解"，**该结论是错的**。本文记录最终方案。
>
> 2026-12-22. An earlier note (2026-11-23) concluded "enforced by EC firmware, unsolvable from macOS" — **that conclusion was wrong**. This document records the final solution.

## 结果 / Results

| 指标 / Metric | 修复前 / Before | 修复后 / After |
|---|---|---|
| 持续 Package 功耗 / Sustained package power | 25 W | **~50 W**（峰值 55 W）|
| 全核平均频率 / All-core average (16T) | ~1.0–1.2 GHz | **~2.76 GHz** |
| 单核最高频率 / Single-core peak | 3.5 GHz（曾被锁）| **4.5 GHz** |
| 温度 / Temperature | 73 °C | 92–95 °C（`Package Hot=0`，未热降频）|
| Windows 野兽模式 / Windows beast mode | 45–55 W | 同左（基准）|

单线程测试 / Single-thread: `Core Max = 4500 MHz`，平均 4026 MHz，package 49–54 W。

## 根因 / Root causes

三个独立的问题叠加在一起 / Three independent problems stacked up:

1. **EC 功耗策略**：EC 在没有执行性能命令时把持续功耗压到 25 W；仅写 `ITSM=4`（EC 0x15 模式位）不够，必须真正执行 `ECCC(0x60,0xA0)` 命令。
   *EC power policy*: the EC clamps sustained power to 25 W unless the performance command `ECCC(0x60,0xA0)` is actually executed. Writing `ITSM=4` (EC 0x15 mode bits) alone is not enough.

2. **RAPL 镜像寄存器**：现代 Intel 平台的 package power limit 除了 MSR 0x610 还有 **`MCHBAR + 0x59A0`**（RAPL PACKAGE_RAPL_LIMIT 镜像）。只改 MSR 不会持续生效，需要直接写 MCHBAR（And 定时重写）。
   *RAPL mirror*: besides MSR 0x610, the package power limit lives at **`MCHBAR + 0x59A0`** (RAPL PACKAGE_RAPL_LIMIT mirror). Writing the MSR alone is not sustained; MCHBAR must be written (and re-written).

3. **HWP 模式下 3.5 GHz 上限**：macOS XCPM 对 Alder Lake（非原生支持）用 HWP 时，请求的 performance level 被硬件按自己的刻度解释，实际最高只能到 ~3.5 GHz。
   *3.5 GHz cap in HWP mode*: on Alder Lake (not natively supported), XCPM uses HWP; the requested performance levels are interpreted by hardware in its own scale, capping the real clock at ~3.5 GHz.
   **解法 / Fix**: 用 CPUFriend 注入频率向量，把 `hwp` 从 on 改为 **off**（配合 EPP=0x00、perf-bias=0x00），让 XCPM 改用传统 P-State 表（表中有 4500 MHz）→ 单核 4.5 GHz。
   Inject frequency vectors via CPUFriend with `hwp` set to **off** (plus EPP=0x00, perf-bias=0x00), so XCPM falls back to the legacy P-State table (which contains 4500 MHz) → 4.5 GHz single-core.

## 关键发现 / Key findings

| 发现 / Finding | 说明 / Notes |
|---|---|
| Deep Idle (S0ix) 不调用 `_WAK` / `_PTS` | 所有依赖 `_WAK` 触发的 ACPI 实验（SSDT-PL45、PL45b、MCHBAR 由 ACPI 写）都无效。验证：SSDT 已加载但 EC 标记字节 0x99 未变。<br>All `_WAK`-triggered experiments were no-ops under S0ix. The SSDT loaded, but the EC marker byte 0x99 never changed. |
| ACPI 改名 `_WAK` → `XWAK` 的必要性 | 我们的 SSDT 才能提供自己的 `_WAK`。但 S0ix 下不会被调用。<br>Needed so our SSDT can define `_WAK`; unused under S0ix. |
| YogaSMC EC 读写的条件 | 必须同时存在 `RE1B` 和 `RECB` 方法（`validateEC` 要求两者），且 `WE1B` 用于写；否则 UserClient 返回 `0xe00002ca`（IOError）。<br>`validateEC` requires both `RE1B` and `RECB`, and `WE1B` for writes; otherwise the UserClient returns `0xe00002ca` (IOError). |
| EC 命令寄存器是 MMIO 不是 EC RAM | `CMDB/DAT0..` 在 `SMA2 = 0xFE0B0A00`（SystemMemory），`MODE` 在 `ERAM = 0xFE0B0300`。用户态无法直接写 MMIO，所以用 SSDT 映射 + `WE1B` 特殊 offset 触发。<br>The command registers live in MMIO (`SMA2 = 0xFE0B0A00`), not EC RAM. We map them in an SSDT and trigger the sequence through a magic `WE1B` offset. |
| 触发方式 / Trigger | `ecwrite write 0x98 1` → `WE1B(0x98)` → SSDT `PERF`：写 `DAT0=0xA0`、`CMDB=0x60`、等 CMDB 清零、`MODE=0x13`。<br>`ecwrite write 0x98 1` invokes `WE1B(0x98)` → SSDT `PERF` sequence. |
| EC dump 对比 | 均衡 vs 野兽的 EC RAM 0x00–0x99 只有 0x15/0x18 模式位和电池/温度遥测，没有功耗寄存器。<br>EC RAM diff (balanced vs beast) shows only mode bits and telemetry — no power register. |
| `voltageshift read` 危险 | 读不存在的 MSR（如 0x1AF）会触发 #GP → kernel panic。应使用 kext 里 `rdmsr_carefully`。<br>Reading a non-existent MSR via voltageshift causes #GP → kernel panic. Use `rdmsr_carefully` inside a kext instead. |

## 最终方案 / Final solution

### 1. ThinkBookPL kext — MCHBAR + MSR 功耗设置

派生自 [KSLengYu/LYLegionECMode](https://github.com/KSLengYu/LYLegionECMode)（MIT），去掉了 Legion 专有的 `GZFD.WMAA` 模式切换，固定目标 PL1/PL2 = **55 W**，并每秒重写：

- `MCHBAR + 0x59A0`（先映射 `MCHBAR+0x5000` 区域）
- `MSR 0x610`（PL1/PL2/Tau，与 MCHBAR 值一致）

源码 / source: `tools/power-limit/ThinkBookPL/`，预编译 / prebuilt: `tools/power-limit/ThinkBookPL.kext`。

状态查询 / status: `sysctl debug.legionec.status`（显示 `target 55/55 W`、`mchbar mapped`、`rewrites` 等）。

### 2. SSDT 触发 EC 性能命令

- `SSDT-ECRW.aml`：`RE1B` / `RECB` / `WE1B`（供 YogaSMC EC 读写），`WE1B(0x98)` 为特殊触发。
- `SSDT-PERF.aml`：映射 `SMA2`/`ERAM`，`PERF` 方法执行 `ECCC(0x60,0xA0)` + `ITSM=4`。

开机自动执行 / run at boot: LaunchDaemon `local.ecperf` 调用 `/usr/local/bin/ecwrite write 0x98 1`（RunAtLoad + 每 5 分钟重试）。
源码 / sources: `tools/power-limit/SSDT-*.dsl`、`tools/power-limit/ecwrite.c`。

### 3. CPUFriend — 关闭 HWP，解锁 4.5 GHz

- `CPUFriend.kext` + `CPUFriendDataProvider.kext`
- 数据基于当前 SMBIOS 的 `Mac-E1008331FDC96864.plist` 频率向量修改：`hwp = off`、`epp = 0x00`、`perf-bias = 0x00`。
- 生成脚本 / generator: `tools/power-limit/make-cpufriend-data.py`（在本机运行，自动读取系统 plist 并生成 `CPUFriendDataProvider.kext`）。

## 复现步骤 / Reproduction

1. 安装 `ThinkBookPL.kext` 到 `EFI/OC/Kexts` 并在 `config.plist → Kernel → Add` 启用。
2. 把 `SSDT-ECRW.aml`、`SSDT-PERF.aml` 加入 `ACPI/Add`，确保 `SSDT-ECRW` 里的 `WE1B` 钩子生效。
3. 安装 `ecwrite` 和 LaunchDaemon（`tools/power-limit/install-power-limit.sh`）。
4. 用 `make-cpufriend-data.py` 生成并安装 `CPUFriendDataProvider.kext`，与 `CPUFriend.kext` 一起加入 `Kernel → Add`（排在 Lilu 之后）。
5. 重启，验证 / verify:
   - `sysctl debug.legionec.status` → `target 55/55 W`
   - `/var/log/ec-perf.log` 有写入记录
   - 单线程测试 / single-thread test → `Core Max 4500 MHz`
   - 16 线程满载 / 16-thread load → package ~50 W、2.7+ GHz、`Package Hot=0`

## 注意 / Caveats

- 改 CPU 电源管理后建议测试一次 S0ix 睡眠/唤醒与麦克风，确认未受影响。
  *Retest S0ix sleep/wake and the microphone after changing CPU power management.*
- `CPUFriendDataProvider` 派生自 Apple 的频率向量 plist：仓库附带生成结果，也提供生成脚本（`tools/power-limit/make-cpufriend-data.py`），可在本机重新生成。
  *The data provider is derived from Apple's frequency-vector plist; the repo ships both the generated kext and the generator script.*
- EC 性能命令（`ECCC(0x60,0xA0)`）同时会切到性能风扇曲线，风扇会明显提速（实测可听到）。55 W 满载温度约 95 °C。若想更凉，把 kext 中目标 PL 改回 45 W。
  *The EC performance command also switches to the performance fan curve (audibly faster). At 55 W the package reaches ~95 °C. Lower the target to 45 W if you prefer cooler operation.*
- 不要用 `voltageshift` 读任意 MSR（缺少 #GP 保护）；本方案不需要它。
  *Do not use voltageshift to read arbitrary MSRs; it lacks #GP protection. This solution does not need it.*
- 已保留 `config.plist` 备份（`*.bak-*`）以便回退。
  *config.plist backups (`*.bak-*`) are kept for rollback.*

## 参考 / References

- [KSLengYu/LYLegionECMode](https://github.com/KSLengYu/LYLegionECMode) — MCHBAR +0x59A0 PL 实现的参考
- [OC-Little-Translated — Enabling CPU Power Management](https://github.com/5T33Z0/OC-Little-Translated/tree/main/01_Adding_missing_Devices_and_enabling_Features/CPU_Power_Management) — 12 代需要 SSDT-PLUG-ALT + Fake CPUID + CPUFriend
- [acidanthera/CPUFriend](https://github.com/acidanthera/CPUFriend) / [CPUFriendFriend](https://github.com/corpnewt/CPUFriendFriend)
- [erpalma/throttled](https://github.com/erpalma/throttled) — RAPL/MCHBAR 寄存器位置参考

## 稳定性：读取 MSR 0x1AF 导致的 panic（2026-12-23，已修复 / Fixed）

- **现象** / *Symptom*：2026-12-23 10:15 与 14:21 两次 kernel panic，报 `kernel stack overflow`，backtrace 含 `org.local.ThinkBookPL (2.0.3)`
- **根因** / *Root cause*：`updateStatusLocked()` 每次 tick 读取 **MSR 0x1AF**（12500H 上不存在）→ `#GP`；XNU 在 exception stack 上执行 `current_kernel_stack_depth()`，把"不在线程 kernel stack 上"误判为栈溢出而 panic
  *`updateStatusLocked()` read **MSR 0x1AF** (not present on 12500H) on every tick → `#GP`; XNU then ran `current_kernel_stack_depth()` on the exception stack and mis-detected it as a stack overflow.*
- **修复** / *Fix*：删掉 1AD/1AE/1AF 三个调试 MSR 的读取（`updateStatusLocked` 与 `start` 各一处），版本 **2.0.4**
  *Removed all 1AD/1AE/1AF debug MSR reads, version **2.0.4**.*
- **教训** / *Lesson*：`Current = 0` 不存在的 MSR 一律不要读；`rdmsr_carefully` 也不能保证安全（与 `voltageshift` 读 0x1AF 的 panic 同源）
  *Never read MSRs that don't exist; `rdmsr_carefully` is not a guarantee.*
