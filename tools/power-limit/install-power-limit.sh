#!/bin/bash
# Install the CPU power-limit / turbo-cap fix (ThinkBook 14+ 2022, i5-12500H).
# Run with sudo from this directory.
set -e
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
DISK=$(diskutil list 2>/dev/null | awk '/EFI +EFI/ {print $NF; exit}')
diskutil mount "$DISK" >/dev/null 2>&1 || true
DST=$(diskutil info "$DISK" | awk -F': *' '/Mount Point:/{print $2}' | tr -d ' ')
OC="$DST/EFI/OC"; K="$OC/Kexts"
[ -d "$OC" ] || { echo "EFI mount failed"; exit 1; }
cp "$OC/config.plist" "$OC/config.plist.bak-powerfix"

# 1) kexts + SSDTs
cp -R "$HERE/prebuilt/ThinkBookPL.kext" "$K/"
cp -R "$HERE/prebuilt/CPUFriend.kext" "$K/"
cp -R "$HERE/prebuilt/CPUFriendDataProvider.kext" "$K/"
cp "$HERE/prebuilt/SSDT-ECRW.aml" "$HERE/prebuilt/SSDT-PERF.aml" "$OC/ACPI/"

python3 - "$OC/config.plist" <<'PY'
import plistlib, sys
p = sys.argv[1]
d = plistlib.load(open(p, 'rb'))
acpi = d['ACPI']['Add']
for path, cm in (('SSDT-ECRW.aml', 'EC read/write + PERF hook'), ('SSDT-PERF.aml', 'EC performance command')):
    if not any(x['Path'] == path for x in acpi):
        acpi.append({'Comment': cm, 'Enabled': True, 'Path': path})
def ke(b, e, c):
    return {'Arch': 'x86_64', 'BundlePath': b, 'Comment': c, 'Enabled': True,
            'ExecutablePath': e, 'MaxKernel': '', 'MinKernel': '', 'PlistPath': 'Contents/Info.plist'}
add = [x for x in d['Kernel']['Add'] if x['BundlePath'] not in
       ('ThinkBookPL.kext', 'CPUFriend.kext', 'CPUFriendDataProvider.kext')]
idx = next((i + 1 for i, x in enumerate(add) if x['BundlePath'] == 'Lilu.kext'), len(add))
add[idx:idx] = [ke('CPUFriend.kext', 'Contents/MacOS/CPUFriend', 'CPUFriend'),
                ke('CPUFriendDataProvider.kext', '', 'hwp off / epp 0 / perf-bias 0'),
                ke('ThinkBookPL.kext', 'Contents/MacOS/ThinkBookPL', 'MCHBAR + MSR PL 55 W')]
d['Kernel']['Add'] = add
open(p, 'wb').write(plistlib.dumps(d))
print('config.plist updated')
PY

# 2) ecwrite tool
clang -O2 -framework IOKit -framework CoreFoundation "$HERE/ecwrite.c" -o /usr/local/bin/ecwrite
chmod +x /usr/local/bin/ecwrite

# 3) EC performance trigger daemon
cat > /usr/local/bin/ec-perf.sh <<'EOF'
#!/bin/bash
/usr/local/bin/ecwrite write 0x98 1 >/var/log/ec-perf.log 2>&1
EOF
chmod +x /usr/local/bin/ec-perf.sh
cat > /Library/LaunchDaemons/local.ecperf.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>local.ecperf</string>
    <key>ProgramArguments</key><array><string>/usr/local/bin/ec-perf.sh</string></array>
    <key>RunAtLoad</key><true/>
    <key>StartInterval</key><integer>300</integer>
</dict>
</plist>
EOF
chmod 644 /Library/LaunchDaemons/local.ecperf.plist
launchctl bootstrap system /Library/LaunchDaemons/local.ecperf.plist 2>/dev/null || true

# 4) old VoltageShift PL daemon would fight this fix — disable it
launchctl bootout system/local.voltageshift-power 2>/dev/null || true
mv /Library/LaunchDaemons/local.voltageshift-power.plist /Library/LaunchDaemons/local.voltageshift-power.plist.disabled 2>/dev/null || true

# 5) keep a copy of this fix in EFI for recovery
mkdir -p "$OC/power-limit-backup"
cp "$HERE/prebuilt"/*.aml "$OC/power-limit-backup/" 2>/dev/null || true
sync
echo "done. Reboot, then: sysctl debug.legionec.status"
