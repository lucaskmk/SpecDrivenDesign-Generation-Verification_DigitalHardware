import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fp_round_numeric_negative_sign_sets_only_top_bit(dut):
    """A negative sign on an exact numeric-path value changes only result(31)."""
    background_result = 0xA5C35A3C
    background_flags = 0x15

    async def drive_and_sample(sign):
        dut.sign.value = sign
        dut.exp.value = 127
        dut.mant.value = 0x4000000
        dut.rm.value = 0x0
        dut.special.value = 0
        dut.special_result.value = background_result
        dut.special_flags.value = background_flags
        await Timer(1, unit="ns")
        return int(dut.result.value), int(dut.flags.value)

    # Positive baseline: exact 1.0 with no flags.
    pos_result, pos_flags = await drive_and_sample(0)
    assert (pos_result, pos_flags) == (0x3F800000, 0x00), (
        f"baseline: expected result=0x3F800000 flags=0x00, "
        f"observed result=0x{pos_result:08X} flags=0x{pos_flags:02X}"
    )

    # Only the sign changes: exact -1.0.
    neg_result, neg_flags = await drive_and_sample(1)
    assert neg_result == 0xBF800000, (
        f"negative sign: expected result=0xBF800000, "
        f"observed result=0x{neg_result:08X}"
    )
    assert neg_flags == 0x00, (
        f"negative sign: expected flags=0x00, observed flags=0x{neg_flags:02X}"
    )
    assert (neg_result ^ pos_result) == 0x80000000, (
        f"sign toggle: expected result difference 0x80000000, "
        f"observed 0x{neg_result ^ pos_result:08X}"
    )
