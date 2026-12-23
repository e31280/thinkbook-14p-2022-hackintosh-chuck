# 内置摄像头（已解决 / Built-in Camera — Solved, 2026-12-23）

> 之前判定「不支持」，实际原因是 **USBMap.kext 的 `model` 匹配键与 SMBIOS 不一致**，导致端口映射从未生效。
> Previously marked "unsupported"; the real cause was a **USBMap `model` key not matching the SMBIOS**, so the port map was never applied.

## 硬件 / Hardware

- Windows 设备：`USB\VID_5986&PID_2146`（Bison/Sunplus UVC 复合设备）
  - `MI_00` Integrated Camera（RGB）
  - `MI_02` Integrated IR Camera
  - `MI_04` APP Mode
- **不是 MIPI/IPU 相机**（Windows 无 Intel IPU/Imaging 设备）
- Windows 位置：`Port_#0006.Hub_#0002`、`PCIROOT(0)#PCI(1400)#USBROOT(0)#USB(6)`、ACPI `XHCI.RHUB.HS06`
  → 相机在 **XHCI port 6 (HS06)**

## 现象 / Symptom

- `system_profiler SPCameraDataType` 为空
- USB 总线上只有鼠标/蓝牙，没有 `5986:2146`

## 排查 / Investigation

| 发现 / Finding | 说明 |
|---|---|
| ACPI `HS01`–`HS10` 都在，`HS06` 下有 `RCAM`/`RCIR` | 端口在 ACPI 里是有定义的 |
| macOS 的 XHCI 只创建了 6 个 USB2 端口 | 1、2、3、7、8（RCIR）、10；**port 6 缺失** |
| `USBMap.kext` 未生效 | controller 上没有 `port-count`/`ports`（merge 未发生） |
| map 的 `model` 键 | 原 map 写的是 `iMacPro1,1`，而本机 SMBIOS 是 `MacBookPro16,1` → IOKit 匹配失败 |
| macOS 26 Tahoe USB 变更 | 还需要 `usb-port-type`（Number）与 `usb-port-number`（Data）两个新键 |
| USBToolBox.kext | 在 Tahoe 上不加载（不依赖它；原生 `AppleUSBHostMergeProperties` 即可） |
| 重新用 USBToolBox 0.2 生成 map | 端口内容与旧 map 相同（相机仍是 port 6），但 `model` 为空 → 仍不匹配 |

## 修复 / Fix

1. `USBMap.kext` 两个 personality 的 `model` 改为 **`MacBookPro16,1`**（必须等于 `PlatformInfo → Generic → SystemProductName`）
2. 每个端口条目补上 Tahoe 新键：
   - `usb-port-type` = `UsbConnector` 的值（Number）
   - `usb-port-number` = `port` 的值（Data）
3. 保留原生 `IOClass = AppleUSBHostMergeProperties`、`CFBundleIdentifier = com.apple.driver.AppleUSBHostMergeProperties`
4. 安装到 `EFI/OC/Kexts/USBMap.kext`，重启

## 结果 / Result

```
ioreg XHCI USB2 端口: HS01..HS07 都出现（含 HS06 / port 6）
ioreg controller: "port-count" 出现（merge 生效）
USB: Integrated RGB Camera (5986:2146, locationID 0x14400000)
system_profiler SPCameraDataType: Integrated Camera
  UVC Camera VendorID_22918 ProductID_8518（0x5986:0x2146）
```

Photo Booth / FaceTime 可正常预览、拍照。

## 关键教训 / Key takeaway

- **USBMap 的 `model` 必须与当前 SMBIOS 型号一致**，否则 map 完全不生效（且没有任何报错）
- macOS 26 需要 `usb-port-type` / `usb-port-number` 新键（旧键保留兼容）
- 判断 map 是否生效：`ioreg` 里 controller 应有 `port-count`

## 文件 / Files

- `EFI/OC/Kexts/USBMap.kext` — 已更新（`model = MacBookPro16,1` + Tahoe 新键）
- 旧备份：`EFI/OC/Kexts/USBMap.kext.orig`（旧 map，`model = iMacPro1,1`）
