# CPU 功耗墙 / 睿频修复文件 / CPU power limit & turbo fix

对应文档 / See: [docs/cpu-power-limit.md](../../docs/cpu-power-limit.md)

## 内容 / Contents

| 文件 / File | 说明 / Description |
|---|---|
| `prebuilt/ThinkBookPL.kext` | 写 `MCHBAR+0x59A0` 与 MSR 0x610，PL1/PL2 = 55 W |
| `prebuilt/CPUFriend.kext` | Acidanthera CPUFriend 1.3.0 |
| `prebuilt/CPUFriendDataProvider.kext` | 频率向量：`hwp=off`、`epp=0x00`、`perf-bias=0x00` → 单核 4.5 GHz |
| `prebuilt/SSDT-ECRW.aml` | `RE1B` / `RECB` / `WE1B`，`WE1B(0x98)` 触发 PERF |
| `prebuilt/SSDT-PERF.aml` | 映射 `SMA2`/`ERAM`，执行 `ECCC(0x60,0xA0)` |
| `ThinkBookPL/` | kext 源码（派生自 KSLengYu/LYLegionECMode，MIT） |
| `ecwrite.c` | YogaSMC UserClient EC 读写工具源码 |
| `make-cpufriend-data.py` | 从本机平台 plist 生成 `CPUFriendDataProvider.kext` |
| `install-power-limit.sh` | 一键安装（ESP + LaunchDaemon + 停用旧 VoltageShift daemon） |

## 安装 / Install

```bash
sudo bash install-power-limit.sh
```

重启后 / After reboot:

```bash
sysctl debug.legionec.status          # target 55/55 W, mchbar mapped
cat /var/log/ec-perf.log              # EC trigger log
```

## 重新生成 CPUFriend 数据 / Regenerate CPUFriend data

```bash
python3 make-cpufriend-data.py /tmp/CPUFriendDataProvider.kext
```

需要本机存在 `/System/Library/Extensions/IOPlatformPluginFamily.kext/.../Mac-E1008331FDC96864.plist`
（MacBookPro16,1 的板号 / board-id for MacBookPro16,1）。

## 回退 / Rollback

- `config.plist.bak-powerfix`（安装时自动生成 / created by the installer）
- 删除 `ThinkBookPL.kext`、`CPUFriend*.kext`、`SSDT-ECRW/PERF`，停用 `local.ecperf`
