# ThinkBook 14 G4+ IAP 黑苹果稳定方案

这是 Lenovo ThinkBook 14 G4+ IAP（`21CX`、i5-12500H、Iris Xe `8086:46A6`）的实机稳定配置。当前验证环境是 macOS Sequoia 15.8.5，build `24H350`。

已验证的功能包括内屏图形加速（2880×1800 @ 90Hz、Metal 2）、ALC257 扬声器/耳机音频、RTL8852BE Wi-Fi、有线网卡、ELAN0662 触摸板以及 S0ix Deep Idle 系统睡眠唤醒（电源键与开盖唤醒）。稳定方案和安装说明在 [docs/chuck-g4iap-46a6.md](docs/chuck-g4iap-46a6.md)。

## 目录

- `EFI/` 是当前稳定 OpenCore 配置
- `patches/` 是本机图形补丁源码
- `tools/validate-stable-efi.py` 检查配置路径、版本、启动参数和隐私占位符
- `tools/power-limit/` 保存 CPU 功耗墙方案

## 快速检查

```bash
python3 tools/validate-stable-efi.py
```

## 重要事项

- WhateverXe 必须使用仓库中的 patched 0.8.7。不要换成通用 0.9.0。
- `-wex-panel-only` 只验证内屏路径，HDMI 和 USB-C 视频输出没有纳入稳定承诺。
- 使用前必须在 `EFI/OC/config.plist` 中填入自己的 SMBIOS。仓库配置使用的是占位符。
- WhateverXe Graphics 安装包没有提交到仓库，需要单独安装匹配版本的 `WhateverXe-Graphics-0.4.6.pkg`。

## 分支

主稳定分支为 `main`（与 `chuck/g4iap-46a6` 同步）。
