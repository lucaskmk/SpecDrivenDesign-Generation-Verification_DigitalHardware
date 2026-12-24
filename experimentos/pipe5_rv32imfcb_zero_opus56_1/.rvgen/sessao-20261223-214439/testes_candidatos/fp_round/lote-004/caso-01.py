import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_round_zero_sig_overrides_exponent_overflow(dut):
    """A zero significand yields +0 with no flags despite an overflowing exponent."""
    # Held constant for the whole test: positive sign, RNE and the first
    # exponent above the finite range.
    dut.sign.value = 0
    dut.exp.value = 255
    dut.rm.value = 0x0

    # Support: a legal nonzero significand makes the overflow path active.
    dut.sig.value = 0x4000000
    await Timer(1, unit="ns")

    context = "(sign=0, exp=255, sig=0x4000000, rm=0x0)"

    expected_result = 0x7F800000
    observed_result = int(dut.result.value)
    assert observed_result == expected_result, (
        f"support result: expected 0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X} {context}"
    )

    expected_flags = 0x05  # OF and NX
    observed_flags = int(dut.flags.value)
    assert observed_flags == expected_flags, (
        f"support flags: expected 0x{expected_flags:02X}, "
        f"observed 0x{observed_flags:02X} {context}"
    )

    # Focal: change only the significand to zero.
    dut.sig.value = 0x0000000
    await Timer(1, unit="ns")

    context = "(sign=0, exp=255, sig=0x0000000, rm=0x0)"

    expected_result = 0x00000000
    observed_result = int(dut.result.value)
    assert observed_result == expected_result, (
        f"zero-significand result: expected 0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X} {context}"
    )

    expected_flags = 0x00
    observed_flags = int(dut.flags.value)
    assert observed_flags == expected_flags, (
        f"zero-significand flags: expected 0x{expected_flags:02X}, "
        f"observed 0x{observed_flags:02X} {context}"
    )
