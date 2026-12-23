# ThinkBook 14 G4+ IAP · Alder Lake-P 46A6

This is the local hardware overlay for Chuck's Lenovo ThinkBook 14 G4+ IAP.

## Hardware

- Product `21CX`, board `LNVNB161216`
- BIOS `HYCN42WW`
- Intel Core i5-12500H, 4 P-cores + 8 E-cores, 16 threads
- Intel Iris Xe `8086:46A6`, 80 EU
- Internal eDP panel `2880x1800`
- Realtek RTL8852BE `10EC:B852`
- ELAN0662 I2C touchpad

## Graphics overlay

The working baseline uses the patched WhateverXe binary from the repository's ThinkBook 14+ bring-up, with the Alder Lake eDP fixes in `patches/WhateverXe-0.8.3-adlp-edp.patch` and the wake fix in `patches/WhateverXe-0.8.1-wake-irq.patch`.

Required OpenCore settings for the 60 MB DVMT firmware are the following.

- `-allow3d -disablegfxfirmware -igfxdvmt -wex-panel-only`
- `DeviceProperties -> PciRoot(0x0)/Pci(0x2,0x0) -> framebuffer-patch-enable = 01000000`
- `DeviceProperties -> PciRoot(0x0)/Pci(0x2,0x0) -> framebuffer-stolenmem = 0000C003`
- `WhateverXe.kext`, `AMFIAnchor.kext`, and `AMFIAnchorInjector.kext` enabled
- `csr-active-config = 03080000`

`-wex-panel-only` intentionally keeps the internal panel path and avoids the unverified USB-C multi-output path.

## Validation

A successful cold boot reported `WEXDisplay13BootReady = Yes`, `N97FramebufferStartAccepted = Yes`, 1536 MB dynamic VRAM, and Metal 2.

Sleep and lid-wake remain separate validation work. Keep a no-acceleration OpenCore fallback available while testing them.
