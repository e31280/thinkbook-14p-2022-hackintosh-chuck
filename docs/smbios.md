# SMBIOS（序列号 / MLB / UUID / ROM）

> 本机 SMBIOS 用 `MacBookPro16,1`。仓库里的 `config.plist` 是**脱敏**的（占位符），本机实际值未提交。
> *This machine uses `MacBookPro16,1`. The repo `config.plist` is sanitized; real values are not committed.*

## 生成 / Generate

1. 用 OpenCore 自带的 `macserial`（在 OpenCorePkg 发行包的 `Utilities/macserial/`）：
   *Use OpenCorePkg's `macserial` utility:*
   ```bash
   macserial -m MacBookPro16,1 -n 10
   ```
   输出 `Serial | MLB` 成对，MLB 必须与 Serial 配对。
   *Output pairs `Serial | MLB`; the MLB must be paired with the serial.*
2. 或使用 [GenSMBIOS](https://github.com/corpnewt/GenSMBIOS)。
   *Or use GenSMBIOS.*
3. `SystemUUID` 用 `uuidgen` 生成；`ROM` 用 6 字节随机值（或本机网卡 MAC）。
   *Generate `SystemUUID` with `uuidgen`; `ROM` is 6 random bytes (or a NIC MAC).*

## 官网确认 / Verify on Apple's site

在 <https://checkcoverage.apple.com> 输入序列号，逐个检查。
*Enter each serial on Apple's Check Coverage page.*

- 期望结果 / *expected*：**"序列号无效 / We're sorry, this serial number is not valid"**
- 依据 Dortania：黑苹果需要用**无效**序列号（没被真机占用，避免冒用他人设备）
  *Per Dortania, an **invalid** serial is required (not owned by a real device).*
- 如果返回了某台真实设备的保修信息，换下一个候选
  *If it returns real warranty info, discard that candidate.*

本次（2026-12-23）：`macserial` 生成 10 组，第 1 组在官网确认为"无效"，采用并写入 ESP。
*2026-12-23: 10 pairs generated; the first was confirmed invalid on Apple's site and installed.*

## 写入位置 / Where to set

`config.plist → PlatformInfo → Generic`：

| 键 | 值 |
|---|---|
| `SystemProductName` | `MacBookPro16,1` |
| `SystemSerialNumber` | 官网确认"无效"的序列号 |
| `MLB` | 与序列号配对的 MLB |
| `SystemUUID` | `uuidgen` |
| `ROM` | 6 字节 |

`PlatformInfo → UpdateSMBIOS = true`，`UpdateSMBIOSMode = Custom`，`Automatic = true`。

> 注意：**USBMap.kext 里的 `model` 必须等于 `SystemProductName`**，否则 USB 端口映射不生效（见 [camera.md](camera.md)）。
> *Note: `USBMap.kext`'s `model` must equal `SystemProductName`, or the USB map will not apply.*

## 相关 / Related

- Siri / iCloud 登录失败多与 Apple ID 未登录有关（见 `docs/siri.md`）
  *Siri/iCloud failures are usually because no Apple ID is signed in (see `docs/siri.md`).*
