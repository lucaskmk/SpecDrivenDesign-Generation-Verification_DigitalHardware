import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fcvt_w_s_positive_overflow_saturates_with_nv_only(dut):
    """FCVT.W.S of 2^31 saturates with NV only; FCVT.WU.S of it is exact."""
    op_fcvt_w_s = 0x8
    op_fcvt_wu_s = 0x9
    two_pow_31_f32 = 0x4F000000

    # Every input is driven; only fp_op changes later in the test.
    dut.rm.value = 0x1
    dut.fs1.value = two_pow_31_f32
    dut.fs2.value = 0xC0ABCDEF
    dut.int_rs1.value = 0x12345678

    # Focal case: 2^31 is one above the signed 32-bit maximum.
    dut.fp_op.value = op_fcvt_w_s
    await Timer(1, unit="ns")

    expected_result = 0x7FFFFFFF
    expected_flags = 0x10
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)
    assert observed_result == expected_result, (
        f"FCVT.W.S fs1=0x{two_pow_31_f32:08X} rm=0x1: "
        f"expected saturated result=0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FCVT.W.S fs1=0x{two_pow_31_f32:08X} rm=0x1: "
        f"expected flags=0x{expected_flags:02X} (NV only, NX clear), "
        f"observed 0x{observed_flags:02X}"
    )

    # Support control: the same operand is in range for the unsigned type.
    dut.fp_op.value = op_fcvt_wu_s
    await Timer(1, unit="ns")

    expected_result = 0x80000000
    expected_flags = 0x00
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)
    assert observed_result == expected_result, (
        f"FCVT.WU.S control fs1=0x{two_pow_31_f32:08X} rm=0x1: "
        f"expected exact result=0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FCVT.WU.S control fs1=0x{two_pow_31_f32:08X} rm=0x1: "
        f"expected flags=0x{expected_flags:02X}, "
        f"observed 0x{observed_flags:02X}"
    )
