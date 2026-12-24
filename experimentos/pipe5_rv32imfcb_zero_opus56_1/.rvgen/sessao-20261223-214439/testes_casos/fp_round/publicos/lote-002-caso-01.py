import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_round_mode_selects_increment_on_even_tie(dut):
    """For a fixed positive even-significand tie, rm alone selects q or q + 1."""
    sign = 0
    exp = 133
    # Retained integer q = 0x923456 (even), discarded G/R/S = 0x4 (exact tie).
    sig = 0x491A2B4

    kept = 0x42923456
    incremented = 0x42923457
    expected_flags = 0x01  # NX only

    modes = (
        ("RNE", 0x0, kept),
        ("RTZ", 0x1, kept),
        ("RDN", 0x2, kept),
        ("RUP", 0x3, incremented),
        ("RMM", 0x4, incremented),
    )

    # These operands stay constant; only rm changes between observations.
    dut.sign.value = sign
    dut.exp.value = exp
    dut.sig.value = sig

    for name, rm, expected in modes:
        dut.rm.value = rm
        await Timer(1, unit="ns")

        context = (
            f"(mode={name}, rm=0x{rm:X}, sign={sign}, exp={exp}, "
            f"sig=0x{sig:07X})"
        )

        # The full-word comparison also covers the sign and exponent fields.
        observed = int(dut.result.value)
        assert observed == expected, (
            f"result: expected 0x{expected:08X}, "
            f"observed 0x{observed:08X} {context}"
        )

        observed_flags = int(dut.flags.value)
        assert observed_flags == expected_flags, (
            f"flags: expected 0x{expected_flags:02X}, "
            f"observed 0x{observed_flags:02X} {context}"
        )
