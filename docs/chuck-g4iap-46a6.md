---
tags:
  - hackintosh
  - thinkbook-14-g4-plus
  - alder-lake
  - whateverxe
status: stable-profile
aliases:
  - ThinkBook 14 G4+ IAP 46A6
updated: 2026-12-23
---

# ThinkBook 14 G4+ IAP 稳定配置

这份配置对应 Lenovo ThinkBook 14 G4+ IAP。它只针对当前验证过的硬件组合维护。

## 适用硬件

| 项目 | 实测值 |
|---|---|
| DMI product | `21CX` |
| Board | `LNVNB161216` |
| BIOS | `HYCN42WW` |
| CPU | Intel Core i5-12500H |
| 核显 | Intel Iris Xe `8086:46A6`，80 EU |
| 内屏 | 2880×1800 eDP |
| Wi-Fi | Realtek RTL8852BE `10EC:B852` |
| 触摸板 | ELAN0662，I2C |
| 系统 | macOS Sequoia 15.8.5，build `24H350` |

## 实测稳定功能

- 内屏图形加速，Metal 2，动态显存上限约 1536 MB
- RTL8852BE Wi-Fi
- 有线网卡
- ELAN0662 触摸板
- 内置键盘和基本 OpenCore 启动

HDMI、USB-C 外接显示器仍不在验证范围。系统睡眠现在改走 S0ix Deep Idle，不能把它等同于已完成的长期稳定验证。`-wex-panel-only` 会主动只走内屏路径。

## 图形加速方案

`EFI/OC/Kexts/WhateverXe.kext` 是同型号方案的 **WhateverXe 0.8.7**，已经包含本机实际使用的 Alder Lake eDP 补丁。不要替换成通用的 0.9.0 二进制，之前的黑屏就是由该替换引起。

对应补丁源码保存在 `patches/`。

- `WhateverXe-0.8.3-adlp-edp.patch` 处理 eDP 启动交接、扫描显存页对齐和内屏单输出接线
- `WhateverXe-0.8.1-wake-irq.patch` 处理内屏唤醒时的中断时序
- `WhateverXe-0.8.1-gamma18-curve.patch` 提供当前背光曲线

当前稳定配置包含以下启动参数。

```text
-allow3d -disablegfxfirmware -igfxdvmt -wex-panel-only
revpatch=cpuname revcpu=1 revcpuname=i5-12500H
```

实机验证过的核显属性如下。

```text
PciRoot(0x0)/Pci(0x2,0x0)
framebuffer-patch-enable = 01000000
framebuffer-stolenmem    = 0000C003
```

`0000C003` 对应 60 MB DVMT。`AMFIAnchor.kext`、`AMFIAnchorInjector.kext` 和 `AMFIPass.kext` 必须保留，`csr-active-config` 使用 `03080000`。

WhateverXe Graphics 安装包没有放进仓库。需要完整图形用户空间时，单独安装与当前 WhateverXe 版本匹配的 `WhateverXe-Graphics-0.4.6.pkg`，不要把安装包提交到 Git。

系统睡眠实验还加入 `S0ixStandby.kext` 和 `SSDT-DEEPIDLE.aml`，并启用 `-wex-d13-sleep-wells`。这条路径需要在实机上验证唤醒。

## 触摸板方案

触摸板使用 `VoodooI2C`。`EFI/OC/Kexts/VoodooI2C.kext/Contents/Info.plist` 已将 Alder Lake I2C 控制器 `8086:51E8` 加入 `VoodooI2CPCILakeController` 的 `IOPCIMatch`。

对应值是下面这一项。

```text
0x51e88086&0xFFFCFFFF
```

实机加载链为 `VoodooI2CController`、`VoodooI2CControllerNub`、`VoodooI2CHIDDevice`、`VoodooI2CPrecisionTouchpadHIDEventDriver`、`VoodooInput` 和 `AppleMultitouchDevice`。

## Wi-Fi 方案

RTL8852BE 使用 `AirPort_RTW89.kext`。OpenCore 中的加载顺序已经固定为下面的顺序。

1. `IOSkywalkFamily.kext`
2. `IO80211FamilyLegacy.kext`
3. `AMFIPass.kext`
4. `AirPort_RTW89.kext`
5. `AirPortRTW89Front.kext`
6. `OwlyAirLinkBridge.kext`

对应配置也保留在 `EFI/OC/config.plist`。不要同时启用旧的 `AirportRTW.kext` 或 `AirportRTW.kext.v230`。

## SMBIOS 和隐私

仓库里的主配置使用占位符，不包含本机序列号、MLB、UUID 或 ROM。

- `EFI/OC/config.plist` 是图形加速配置

首次使用前必须为自己的机器生成 SMBIOS，并把四个字段写入实际使用的配置。不要把生成后的配置重新提交到公共仓库。

## 安装

1. 先备份当前 ESP 中的 `EFI` 目录。
2. 将仓库中的 `EFI` 复制到 ESP 根目录。
3. 在 `EFI/OC/config.plist` 中填入自己的 SMBIOS。
4. 用 `python3 tools/validate-stable-efi.py` 检查配置和文件路径。
5. 重启后从 OpenCore 选择 macOS。

## 睡眠验证

进入系统后确认 `IOPMDeepIdleSupported = Yes`，然后测试短时间睡眠和唤醒。若仍黑屏，先用 Git 上一个稳定提交恢复 EFI。

```bash
ioreg -rd1 -c IOPMrootDomain | grep IOPMDeepIdleSupported
kmutil showloaded | grep S0ixStandby
pmset -g log | grep -E "Entering Sleep|Wake|Failure"
```

## 验证命令

```bash
python3 tools/validate-stable-efi.py
```

进入 macOS 后可检查以下结果。

```text
WEXDisplay13BootReady = Yes
N97FramebufferStartAccepted = Yes
N97NativeStartAllowed = Yes
Metal Support = Metal 2
```
