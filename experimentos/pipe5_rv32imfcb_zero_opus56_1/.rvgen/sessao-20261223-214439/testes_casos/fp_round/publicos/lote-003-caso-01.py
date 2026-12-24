import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_round_exponent_above_finite_range_overflows(dut):
    """An exponent of 255 replaces the packed value with +infinity and sets OF, NX."""
    sign = 0
    sig = 0x491A2B0  # Leading one, asymmetric fraction 0x123456, G/R/S = 0
    rm = 0x0  # RNE

    async def check(exp, expected_result, expected_flags, label):
        """Drive only exp, let the outputs settle and compare every output bit."""
        dut.exp.value = exp
        await Timer(1, unit="ns")

        context = f"({label}: sign={sign}, exp={exp}, sig=0x{sig:07X}, rm=0x{rm:X})"

        observed_result = int(dut.result.value)
        assert observed_result == expected_result, (
            f"result: expected 0x{expected_result:08X}, "
            f"observed 0x{observed_result:08X} {context}"
        )

        observed_flags = int(dut.flags.value)
        assert observed_flags == expected_flags, (
            f"flags (NV,DZ,OF,UF,NX): expected 0x{expected_flags:02X}, "
            f"observed 0x{observed_flags:02X} {context}"
        )

    # These inputs stay fixed for the whole test.
    dut.sign.value = sign
    dut.sig.value = sig
    dut.rm.value = rm

    # Support only: exact in-range normal value, packed unchanged with no flags.
    await check(133, 0x42923456, 0x00, "in-range reference")

    # Focal behavior: only exp changes, to the first value above the finite range.
    # The fraction must be cleared, and OF and NX set despite G/R/S being zero.
    await check(255, 0x7F800000, 0x05, "exponent overflow")
