DefinitionBlock ("", "SSDT", 2, "OC", "PERF", 0x00000001)
{
    External (\_SB.PC00.LPCB.H_EC, DeviceObj)

    Scope (\_SB.PC00.LPCB.H_EC)
    {
        OperationRegion (SMAW, SystemMemory, 0xFE0B0A00, 0x80)
        Field (SMAW, ByteAcc, NoLock, Preserve)
        {
            CMDB,   8,
            STAT,   8,
            NUMB,   8,
            DAT0,   8,
            DAT1,   8,
            DAT2,   8
        }
        OperationRegion (ERAW, SystemMemory, 0xFE0B0300, 0xFF)
        Field (ERAW, ByteAcc, NoLock, Preserve)
        {
            Offset (0x15),
            MODE,   8
        }
        OperationRegion (MRK2, EmbeddedControl, 0x99, One)
        Field (MRK2, ByteAcc, NoLock, Preserve) { MARK, 8 }

        Method (PERF, 0, NotSerialized)
        {
            MARK = 0x11
            DAT0 = 0xA0
            DAT1 = 0
            DAT2 = 0
            CMDB = 0x60
            Local0 = 0x100
            While ((Local0 && CMDB))
            {
                Sleep (0x02)
                Local0--
            }
            MODE = 0x13
            MARK = 0x22
        }
    }
}
