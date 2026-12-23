DefinitionBlock ("", "SSDT", 2, "OC", "ECRW", 0x00000001)
{
    External (\_SB.PC00.LPCB.H_EC, DeviceObj)
    External (\_SB.PC00.LPCB.H_EC.PERF, MethodObj)
    Scope (\_SB.PC00.LPCB.H_EC)
    {
        Method (RE1B, 1, NotSerialized)
        {
            OperationRegion (ERM1, EmbeddedControl, Arg0, One)
            Field (ERM1, ByteAcc, NoLock, Preserve) { BYTE, 8 }
            Return (BYTE)
        }
        Method (RECB, 2, Serialized)
        {
            Arg1 = ((Arg1 + 0x07) >> 0x03)
            Name (TEMP, Buffer (Arg1) {})
            Arg1 += Arg0
            Local0 = Zero
            While ((Arg0 < Arg1))
            {
                TEMP [Local0] = RE1B (Arg0)
                Arg0++
                Local0++
            }
            Return (TEMP)
        }
        Method (WE1B, 2, NotSerialized)
        {
            If ((Arg0 == 0x98))
            {
                \_SB.PC00.LPCB.H_EC.PERF ()
                Return ()
            }
            OperationRegion (ERM2, EmbeddedControl, Arg0, One)
            Field (ERM2, ByteAcc, NoLock, Preserve) { BYTE, 8 }
            BYTE = Arg1
        }
    }
}
