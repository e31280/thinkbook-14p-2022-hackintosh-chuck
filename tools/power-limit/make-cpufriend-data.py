#!/usr/bin/env python3
# Rebuild CPUFriendDataProvider.kext from the current system's platform plist:
#   hwp = off, epp = 0x00, perf-bias = 0x00  (unlocks 4.5 GHz on Alder Lake)
# Usage: python3 make-cpufriend-data.py [output-dir]
import plistlib, binascii, os, sys

SRC = "/System/Library/Extensions/IOPlatformPluginFamily.kext/Contents/PlugIns/X86PlatformPlugin.kext/Contents/Resources/Mac-E1008331FDC96864.plist"
OUT = sys.argv[1] if len(sys.argv) > 1 else "CPUFriendDataProvider.kext"
EPP = "6570700000000000000000000000000000000000"
PB  = "706572662D626961730000000000000000000000"

d = plistlib.load(open(SRC, "rb"))
fv = d["IOPlatformPowerProfile"]["FrequencyVectors"]
new = []
for x in fv:
    h = binascii.hexlify(x).decode().upper()
    for marker in (EPP, PB):
        i = h.find(marker)
        if i >= 0:
            h = h[:i + len(marker)] + "00" + h[i + len(marker) + 2:]
    i = h.find("687770")          # "hwp"
    j = h.find("6F6E", i)         # "on"
    if i >= 0 and j > 0:
        h = h[:j - 8] + "00" + h[j - 8 + 2:]
    new.append(binascii.unhexlify(h))
d["IOPlatformPowerProfile"]["FrequencyVectors"] = new

kext = os.path.join(OUT, "Contents")
os.makedirs(kext, exist_ok=True)
info = {
    "CFBundleIdentifier": "org.acidanthera.driver.CPUFriendDataProvider",
    "CFBundleInfoDictionaryVersion": "6.0",
    "CFBundleName": "CPUFriendDataProvider",
    "CFBundlePackageType": "KEXT",
    "CFBundleShortVersionString": "1.0.1",
    "CFBundleVersion": "1.0.1",
    "IOKitPersonalities": {
        "CPUFriendDataProvider": {
            "cf-frequency-data": plistlib.dumps(d),
            "CFBundleIdentifier": "com.apple.driver.AppleACPIPlatform",
            "IOClass": "AppleACPICPU",
            "IONameMatch": "processor",
            "IOProbeScore": 1100,
            "IOProviderClass": "IOACPIPlatformDevice",
        }
    },
    "OSBundleRequired": "Root",
}
plistlib.dump(info, open(os.path.join(kext, "Info.plist"), "wb"))
print("wrote", OUT)
