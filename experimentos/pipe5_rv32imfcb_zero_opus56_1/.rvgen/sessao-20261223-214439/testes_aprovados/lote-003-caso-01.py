import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fcvt_w_s_rm_alone_selects_rounded_integer(dut):
    """For a fixed halfway operand, rm alone picks the neighbouring integer."""
    fp_op = 0x8  # FCVT.W.S
    fs1 = 0x40200000  # +2.5: tie between 2 (even) and 3
    fs2 = 0xC0ABCDEF  # unused by FCVT.W.S
    int_rs1 = 0x12345678  # unused by FCVT.W.S
    expected_flags = 0x01  # NX only

    # (mode name, rm encoding, expected integer) from the contract table.
    cases = (
        ("RNE", 0x0, 0x00000002),
        ("RTZ", 0x1, 0x00000002),
        ("RDN", 0x2, 0x00000002),
        ("RUP", 0x3, 0x00000003),
        ("RMM", 0x4, 0x00000003),
    )

    # Every input is driven before the first read; only rm changes afterwards.
    dut.fp_op.value = fp_op
    dut.rm.value = cases[0][1]
    dut.fs1.value = fs1
    dut.fs2.value = fs2
    dut.int_rs1.value = int_rs1

    for mode, rm, expected_result in cases:
        dut.rm.value = rm
        await Timer(1, unit="ns")

        observed_result = int(dut.result.value)
        observed_flags = int(dut.flags.value)
        context = (
            f"FCVT.W.S rm={mode} (0x{rm:X}) fs1=0x{fs1:08X} "
            f"fs2=0x{fs2:08X} int_rs1=0x{int_rs1:08X}"
        )

        assert observed_result == expected_result, (
            f"{context}: expected result=0x{expected_result:08X}, "
            f"observed 0x{observed_result:08X}"
        )
        assert observed_flags == expected_flags, (
            f"{context}: expected flags=0x{expected_flags:02X} (NX only), "
            f"observed 0x{observed_flags:02X}"
        )
