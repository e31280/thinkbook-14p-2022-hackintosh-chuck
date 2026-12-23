# 亮度键“到不了最高”与滑杆显示 / Brightness keys "can't reach max" & slider display

> 2026-12-23。结论：**EC/ACPI 通知会在快速连按时合并丢事件**；滑杆看起来“差一点”是 Control Center 的**圆形滑块只在悬停/拖动时绘制**。
> 2026-12-23. Conclusion: **the EC/ACPI notification coalesces events on rapid presses**, and the "slightly short" slider is Control Center's **hover-only thumb rendering**.

## 现象 / Symptoms

- 键盘亮度键有时到不了最亮（亮度条停在约 87.5% = 896/1024）
- 鼠标滑杆可以拉到 100%（1024）
- 鼠标拉到最大 → 键盘降一档（960）→ 键盘升一档 → 滑杆看起来仍“差一点点”（实际值已回到 1024）
  *Mouse to max → key down once (960) → key up once → slider still looks "slightly short" (value is back to 1024).*

## 亮度参数 / Brightness parameters

`AppleBacklightDisplay` 的 `IODisplayParameters`：

| 参数 | 范围 | 说明 |
|---|---|---|
| `brightness` | 0..1024 | 16 级，步长 64（每级 1/16） |
| `linear-brightness` | 0..65403 | 由 WEX 注入的 PWM 曲线映射 |
| `usable-linear-brightness` | 655..65403 | |
| `bklt` | 0..65535 | 静态值，不随亮度变化（不要用它判断亮度） |
| `fade-time1/2/3` | 500/4000/500 ms | 淡入时间 |

`DisplayServicesGetBrightness` 返回 `brightness / 1024`，与控制中心滑杆/系统设置读到的是同一个值。

## 排查过程 / Investigation

| 测试 | 结果 |
|---|---|
| 单次按键 | 精确 ±64 |
| 慢按 3 次亮度-（间隔 ≥1s） | 3 次全部生效（896→704） |
| **快按 3 次亮度-** | **只生效 2 次（896→896）** |
| 三个 `fade-time` 改到 100ms 后快按 | 仍然丢（排除淡入） |
| `IODisplayParameters` 曲线 | WEX 已注入 `F19T140c`（指数型 PWM 曲线，感知均匀）；「分级不均匀」那种 AppleBacklightInjector 问题不存在 |
| WEX 源码 | 只提供 PWM 曲线和 `bklt` 属性，不参与按键步进 |
| 虚拟 HID / CGEvent 模拟 | 无法走通（亮度键走 ACPI Notify → BrightnessKeys → NX 媒体键，不是普通 HID 消费者事件；虚拟 HID 需要 entitlement） |
| **带计数器的调试版 BrightnessKeys** | 快按 3 次 → `BKNotifyDown +2`；慢按 3 次 → `+3` |

调试版 BrightnessKeys（1.0.4）在 `_panelNotification` 里加计数，`setProperty` 写入 `BKNotifyUp/Down/Total`，通过 `ioreg` 读取。
*The diagnostic BrightnessKeys (1.0.4) counted notifications and published `BKNotifyUp/Down/Total` via `setProperty`, read with `ioreg`.*

## 根因 / Root cause

```
EC Q8E/Q8F → Notify(GFX0.DD1F, 0x86/0x87) → BrightnessKeys → NX 亮度键 → WindowServer
   ↑
   快速连按时 EC 只发 2 个查询事件（或 AppleACPIEC 合并），第 3 个 Notify 从未到达 macOS
```

- 键盘、映射、BrightnessKeys、WindowServer、WEX、淡入全部排除
- 这是 EC 固件/ACPI 层的丢事件，macOS 侧无法补回

## Slider 显示 / Slider rendering

按键调整后滑杆看起来“差一点点”，但数值已经是 1024。截图逐像素分析：

| | 白色填充 | 末端白色高度 |
|---|---|---|
| 鼠标拖动（1024） | 87 → 521 | 26–28px（圆形滑块可见） |
| 按键（1024） | 95 → 513（对齐后 505） | 8px（无滑块圆点） |

`brightness = 1024`、`DisplayServicesGetBrightness = 1.0`，有效值位置都在 505。
Control Center 的圆形滑块**只在鼠标悬停/拖动时绘制**；不悬停时填充条停在“值的位置”（轨道预留了圆点半径），所以右边露出约 14px 灰色。
*The Control Center thumb is only drawn on hover/drag. Without it the fill stops at the value position (the track reserves the thumb radius), leaving ~14px grey.*

**悬停验证 / Verify**: 按键后把鼠标移到亮度条上悬停，圆点出现即满格。

## 可用办法 / Workarounds

1. **慢按**（间隔 ≥0.5s）：实测 100% 到 1024
2. **鼠标 / 控制中心滑杆**：直接到 1024
3. （可选）后台工具：检测 896→960 的键盘步进跳变并补到 1024
   *Optional daemon: detect the 896→960 keyboard step and top up to 1024.*

## 备注 / Notes

- 调试版 BrightnessKeys 已移除，恢复原版 1.0.3
- 编译调试版时踩过的坑（供参考）：
  - 源码里的 `Info.plist` 是 Xcode 模板（`$(EXECUTABLE_NAME)` 等），要使用 release 的 Info.plist
  - 需要 `KMOD_EXPLICIT_DECL` 且放在 `extern "C"` 里，否则 `_start`/`_stop` 被 C++ 改名，内核报 "start pointer is outside of kext range"
  - 参考 `tools/power-limit/ThinkBookPL` 的构建方式
