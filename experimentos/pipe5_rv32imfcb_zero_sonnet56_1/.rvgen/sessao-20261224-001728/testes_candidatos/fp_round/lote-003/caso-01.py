import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fp_round_places_fraction_bits(dut):
    """A single significand fraction bit lands on the matching result fraction bit."""
    integer_bit = 0x4000000
    baseline_result = 0x3F800000  # +1.0: sign 0, exponent field 127, fraction 0

    # Fixed context: positive value, numeric path, distinctive bypass background.
    dut.sign.value = 0
    dut.exp.value = 127
    dut.mant.value = integer_bit
    dut.rm.value = 0x0
    dut.special.value = 0
    dut.special_result.value = 0xA5C35A3C
    dut.special_flags.value = 0x15
    await Timer(1, unit="ns")

    # (significand bit, result bit): lowest, off-center interior, highest.
    # The interior position is not the middle of the field, so reversal shows.
    cases = (
        (3, 0),
        (9, 6),
        (25, 22),
    )

    for mant_bit, result_bit in cases:
        mant = integer_bit | (1 << mant_bit)  # guard, round and sticky stay clear
        dut.mant.value = mant
        await Timer(1, unit="ns")

        expected_result = baseline_result | (1 << result_bit)
        observed_result = int(dut.result.value)
        observed_flags = int(dut.flags.value)

        assert (observed_result, observed_flags) == (expected_result, 0x00), (
            f"mant=0x{mant:07X}: expected result=0x{expected_result:08X} "
            f"flags=0x00, observed result=0x{observed_result:08X} "
            f"flags=0x{observed_flags:02X}"
        )
