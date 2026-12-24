import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fp_op_alone_selects_operation(dut):
    """Changing only fp_op selects the operation and its operand source."""
    rm = 0x1  # RTZ
    fs1 = 0x4B123456  # positive normal, exact integer 0x00923456
    fs2 = 0xC0ABCDEF  # negative normal
    int_rs1 = 0x12345678  # positive, inexact in binary32

    # (fp_op, operation, expected result, expected flags)
    # flags = NV, DZ, OF, UF, NX (bit 4 down to bit 0)
    cases = (
        (0x0, "FSGNJ.S", 0xCB123456, 0x00),
        (0x1, "FSGNJN.S", 0x4B123456, 0x00),
        (0x2, "FSGNJX.S", 0xCB123456, 0x00),
        (0x3, "FMIN.S", 0xC0ABCDEF, 0x00),
        (0x4, "FMAX.S", 0x4B123456, 0x00),
        (0x5, "FEQ.S", 0x00000000, 0x00),
        (0x6, "FLT.S", 0x00000000, 0x00),
        (0x7, "FLE.S", 0x00000000, 0x00),
        (0x8, "FCVT.W.S", 0x00923456, 0x00),
        (0x9, "FCVT.WU.S", 0x00923456, 0x00),
        (0xA, "FCVT.S.W", 0x4D91A2B3, 0x01),
        (0xB, "FCVT.S.WU", 0x4D91A2B3, 0x01),
        (0xC, "FMV.X.W", 0x4B123456, 0x00),
        (0xD, "FMV.W.X", 0x12345678, 0x00),
        (0xE, "FCLASS.S", 0x00000040, 0x00),
    )

    # Drive every input to a known value; only fp_op changes afterwards.
    dut.fp_op.value = cases[0][0]
    dut.rm.value = rm
    dut.fs1.value = fs1
    dut.fs2.value = fs2
    dut.int_rs1.value = int_rs1

    for fp_op, name, expected_result, expected_flags in cases:
        dut.fp_op.value = fp_op
        await Timer(1, unit="ns")

        observed_result = int(dut.result.value)
        observed_flags = int(dut.flags.value)
        context = (
            f"{name} fp_op=0x{fp_op:X} rm=0x{rm:X} fs1=0x{fs1:08X} "
            f"fs2=0x{fs2:08X} int_rs1=0x{int_rs1:08X}"
        )

        assert observed_result == expected_result, (
            f"{context}: expected result=0x{expected_result:08X}, "
            f"observed 0x{observed_result:08X}"
        )
        assert observed_flags == expected_flags, (
            f"{context}: expected flags=0x{expected_flags:02X}, "
            f"observed 0x{observed_flags:02X}"
        )
