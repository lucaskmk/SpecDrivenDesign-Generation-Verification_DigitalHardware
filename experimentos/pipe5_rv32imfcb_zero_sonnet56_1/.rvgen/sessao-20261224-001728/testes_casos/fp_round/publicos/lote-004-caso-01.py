import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fp_round_places_biased_exponent_in_exponent_field(dut):
    """Exact normal values carry the exp input into result bits 30..23."""
    # Hold every factor except the exponent: positive, exact 1.0 significand,
    # round-to-nearest-even, numeric path, distinctive bypass background.
    dut.sign.value = 0
    dut.mant.value = 0x4000000
    dut.rm.value = 0x0
    dut.special.value = 0
    dut.special_result.value = 0xA5C35A3C
    dut.special_flags.value = 0x15

    exponents = (
        0x01,  # smallest normal exponent
        0x02,
        0x04,
        0x08,
        0x10,
        0x20,
        0x40,
        0x80,
        0x0F,
        0xF0,
        0x55,
        0xAA,
        0x13,
        0xC8,
        0xFE,  # largest normal exponent
    )

    for biased_exp in exponents:
        dut.exp.value = biased_exp
        await Timer(1, unit="ns")

        result = int(dut.result.value)
        flags = int(dut.flags.value)
        observed_sign = (result >> 31) & 0x1
        observed_exp = (result >> 23) & 0xFF
        observed_fraction = result & 0x7FFFFF

        context = (
            f"exp=0x{biased_exp:02X}: observed result=0x{result:08X} "
            f"flags=0x{flags:02X}"
        )
        assert observed_sign == 0x0, (
            f"{context}; expected sign=0x0, observed sign=0x{observed_sign:X}"
        )
        assert observed_exp == biased_exp, (
            f"{context}; expected exponent field=0x{biased_exp:02X}, "
            f"observed exponent field=0x{observed_exp:02X}"
        )
        assert observed_fraction == 0x0, (
            f"{context}; expected fraction=0x000000, "
            f"observed fraction=0x{observed_fraction:06X}"
        )
        assert flags == 0x00, (
            f"{context}; expected flags=0x00, observed flags=0x{flags:02X}"
        )
