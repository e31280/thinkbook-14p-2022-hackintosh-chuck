#!/usr/bin/env python3
"""Validate the checked-in ThinkBook stable EFI without touching a live ESP."""
from __future__ import annotations

import plistlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STABLE = ROOT / "EFI" / "OC" / "config.plist"
FALLBACK = ROOT / "profiles" / "config-no-gfx.plist"
REQUIRED_KEXTS = {
    "Lilu.kext",
    "VirtualSMC.kext",
    "WhateverXe.kext",
    "AMFIAnchor.kext",
    "AMFIAnchorInjector.kext",
    "AMFIPass.kext",
    "IOSkywalkFamily.kext",
    "IO80211FamilyLegacy.kext",
    "AirPort_RTW89.kext",
    "IntelMausi.kext",
    "VoodooI2C.kext",
    "VoodooI2CHID.kext",
    "VoodooPS2Controller.kext",
}
REQUIRED_ARGS = {
    "-allow3d",
    "-disablegfxfirmware",
    "-igfxdvmt",
    "-wex-panel-only",
    "revpatch=cpuname",
    "revcpu=1",
    "revcpuname=i5-12500H",
}

def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")

def load(path: Path) -> dict:
    if not path.is_file():
        fail(f"missing plist: {path}")
    try:
        return plistlib.loads(path.read_bytes())
    except Exception as exc:
        fail(f"invalid plist {path}: {exc}")

def generic_is_sanitized(config: dict) -> bool:
    gen = config.get("PlatformInfo", {}).get("Generic", {})
    return (
        gen.get("SystemSerialNumber") == "REPLACE-WITH-YOUR-SERIAL"
        and gen.get("MLB") == "REPLACE-WITH-YOUR-MLB"
        and gen.get("SystemUUID") == "00000000-0000-0000-0000-000000000000"
        and gen.get("ROM") == b"\0" * 6
    )

def enabled_paths(config: dict) -> list[Path]:
    paths: list[Path] = []
    for entry in config.get("ACPI", {}).get("Add", []):
        if entry.get("Enabled"):
            paths.append(ROOT / "EFI" / "OC" / "ACPI" / entry["Path"])
    for entry in config.get("UEFI", {}).get("Drivers", []):
        if entry.get("Enabled"):
            paths.append(ROOT / "EFI" / "OC" / "Drivers" / entry["Path"])
    for entry in config.get("Kernel", {}).get("Add", []):
        if entry.get("Enabled"):
            paths.append(ROOT / "EFI" / "OC" / "Kexts" / entry["BundlePath"])
    return paths

def enabled_kexts(config: dict) -> set[str]:
    return {
        entry.get("BundlePath", "").split("/", 1)[0]
        for entry in config.get("Kernel", {}).get("Add", [])
        if entry.get("Enabled")
    }

def main() -> int:
    stable = load(STABLE)
    fallback = load(FALLBACK)
    for label, config in (("stable", stable), ("fallback", fallback)):
        missing = [str(p.relative_to(ROOT)) for p in enabled_paths(config) if not p.exists()]
        if missing:
            fail(f"{label} has missing enabled paths: {', '.join(missing)}")
        if not generic_is_sanitized(config):
            fail(f"{label} contains non-placeholder SMBIOS values")

    args = set(stable["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]["boot-args"].split())
    missing_args = sorted(REQUIRED_ARGS - args)
    if missing_args:
        fail(f"stable boot-args missing: {', '.join(missing_args)}")

    gpu = stable["DeviceProperties"]["Add"].get("PciRoot(0x0)/Pci(0x2,0x0)", {})
    if gpu.get("framebuffer-patch-enable") != b"\x01\x00\x00\x00":
        fail("stable framebuffer-patch-enable is not 01000000")
    if gpu.get("framebuffer-stolenmem") != b"\x00\x00\xc0\x03":
        fail("stable framebuffer-stolenmem is not 0000C003")
    csr = stable["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"].get("csr-active-config")
    if csr != b"\x03\x08\x00\x00":
        fail("stable csr-active-config is not 03080000")

    kexts = enabled_kexts(stable)
    missing_kexts = sorted(REQUIRED_KEXTS - kexts)
    if missing_kexts:
        fail(f"stable config missing enabled kexts: {', '.join(missing_kexts)}")
    if "WhateverXe.kext" in enabled_kexts(fallback):
        fail("fallback still enables WhateverXe")

    wex_info = plistlib.loads((ROOT / "EFI/OC/Kexts/WhateverXe.kext/Contents/Info.plist").read_bytes())
    if wex_info.get("CFBundleShortVersionString") != "0.8.7":
        fail("WhateverXe is not the verified 0.8.7 build")
    i2c_info = plistlib.loads((ROOT / "EFI/OC/Kexts/VoodooI2C.kext/Contents/Info.plist").read_bytes())
    match = i2c_info.get("IOKitPersonalities", {}).get("VoodooI2CPCILakeController", {}).get("IOPCIMatch", "")
    if "0x51e88086&0xfffcffff" not in match.lower():
        fail("VoodooI2C 51E8 controller match is missing")

    print("stable EFI validation passed")
    print("WhateverXe", wex_info.get("CFBundleShortVersionString"))
    print("enabled kexts", len(kexts))
    print("fallback graphics", "disabled")
    return 0

if __name__ == "__main__":
    sys.exit(main())
