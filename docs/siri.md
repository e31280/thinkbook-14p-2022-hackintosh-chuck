# Siri 无回应（Apple ID 未登录）/ Siri not responding

## 现象 / Symptom

手动唤醒 Siri 可以打开，但说话不回应。*Siri opens on hotkey but never replies.*

## 日志证据 / Evidence

`assistantd` 连接 Siri 服务器时：

```
received client cert challenge
responding to client cert challenge {credential=false}
boringssl ... read alert, level: fatal, description: handshake failure
```

服务器要求**客户端证书**，本地没有 → TLS 握手失败 → 无回应。
*The server requests a **client certificate**; none is available → TLS handshake fails.*

账号侧确认 *Account side*：

- `Accounts4.sqlite` 只有本地账户和日历订阅，**没有 Apple 账户**
- `~/Library/Preferences/MobileMeAccounts.plist` 不存在
- 日志还有 `Failed to resolve Shortcuts iCloud directory`、`ubiquityIdentityToken` 报错

## 结论 / Conclusion

**Siri 需要登录 Apple ID（iCloud）**。未登录时拿不到客户端证书，请求被服务器拒绝。
*Siri requires an Apple ID sign-in; without it there is no client certificate.*

## 处理 / Fix

1. 系统设置 → Apple ID 登录
2. 重启后再试 Siri

如登录失败，先确认 SMBIOS 有效（见 [smbios.md](smbios.md)）；本机已换成官网确认"无效"的序列号。
*If sign-in fails, check the SMBIOS (see smbios.md).*
