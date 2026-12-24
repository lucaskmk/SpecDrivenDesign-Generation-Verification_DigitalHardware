import cocotb
from cocotb.triggers import Timer


EXP_BIAS = 127          # same exponent as the already-witnessed exact-one baseline
SIG_ZERO = 0x0000000    # leading one, fraction, guard, round and sticky all clear

# The five legal rounding-mode codes.
LEGAL_MODES = (
    (0x0, "RNE"),
    (0x1, "RTZ"),
    (0x2, "RDN"),
    (0x3, "RUP"),
    (0x4, "RMM"),
)

LEGAL_FLAG_VALUES = (0x00, 0x01, 0x03, 0x05)


@cocotb.test()
async def test_fp_round_zero_significand_packs_signed_zero(dut):
    """All-zero significand packs as a signed zero with no flags for every legal mode and both signs."""
    # Entity is purely combinational (no clk, no rst): drive every input to a known value first.
    dut.sign.value = 0
    dut.exp.value = EXP_BIAS
    dut.sig.value = SIG_ZERO
    dut.rm.value = 0x0
    await Timer(1, unit="ns")

    observations = {}

    for sign in (0, 1):
        expected_result = 0x80000000 if sign == 1 else 0x00000000
        expected_flags = 0x00

        for rm_code, rm_name in LEGAL_MODES:
            dut.sign.value = sign
            dut.exp.value = EXP_BIAS
            dut.sig.value = SIG_ZERO
            dut.rm.value = rm_code

            await Timer(1, unit="ns")

            result_value = dut.result.value
            flags_value = dut.flags.value
            assert result_value.is_resolvable, (
                "fp_round(sign=%d, exp=%d, sig=0x%07X, rm=0x%X %s): "
                "expected a fully resolved result, observed %s"
                % (sign, EXP_BIAS, SIG_ZERO, rm_code, rm_name, str(result_value))
            )
            assert flags_value.is_resolvable, (
                "fp_round(sign=%d, exp=%d, sig=0x%07X, rm=0x%X %s): "
                "expected fully resolved flags, observed %s"
                % (sign, EXP_BIAS, SIG_ZERO, rm_code, rm_name, str(flags_value))
            )

            observed_result = int(result_value)
            observed_flags = int(flags_value)
            observations[(sign, rm_code)] = (observed_result, observed_flags)

            context = "fp_round(sign=%d, exp=%d, sig=0x%07X, rm=0x%X %s)" % (
                sign, EXP_BIAS, SIG_ZERO, rm_code, rm_name
            )

            # result(31) follows the driven sign.
            observed_sign = (observed_result >> 31) & 0x1
            assert observed_sign == sign, (
                "%s: expected result bit 31 = %d, observed %d (result=0x%08X)"
                % (context, sign, observed_sign, observed_result)
            )

            # Exponent field must be zero and must not echo the driven exponent.
            observed_exp_field = (observed_result >> 23) & 0xFF
            assert observed_exp_field == 0x00, (
                "%s: expected exponent field 0x00, observed 0x%02X (result=0x%08X)"
                % (context, observed_exp_field, observed_result)
            )

            # Whole magnitude (exponent field and fraction) must be zero.
            observed_magnitude = observed_result & 0x7FFFFFFF
            assert observed_magnitude == 0x00000000, (
                "%s: expected result bits 30..0 = 0x00000000, observed 0x%08X"
                % (context, observed_magnitude)
            )

            # Full comparison of both outputs.
            assert (observed_result, observed_flags) == (expected_result, expected_flags), (
                "%s: expected result=0x%08X flags=0x%02X, observed result=0x%08X flags=0x%02X"
                % (context, expected_result, expected_flags, observed_result, observed_flags)
            )

            # Flag invariants: NV and DZ always zero, flags within the legal set.
            assert (observed_flags >> 3) & 0x3 == 0x0, (
                "%s: expected NV and DZ (flags bits 4..3) = 0x0, observed 0x%X (flags=0x%02X)"
                % (context, (observed_flags >> 3) & 0x3, observed_flags)
            )
            assert observed_flags in LEGAL_FLAG_VALUES, (
                "%s: expected flags in {0x00, 0x01, 0x03, 0x05}, observed 0x%02X"
                % (context, observed_flags)
            )

    # Magnitude and flags must be identical across all five legal modes and both signs.
    reference_magnitude = observations[(0, 0x0)][0] & 0x7FFFFFFF
    reference_flags = observations[(0, 0x0)][1]
    for (sign, rm_code), (observed_result, observed_flags) in sorted(observations.items()):
        assert (observed_result & 0x7FFFFFFF, observed_flags) == (reference_magnitude, reference_flags), (
            "fp_round(sign=%d, exp=%d, sig=0x%07X, rm=0x%X): expected magnitude=0x%08X flags=0x%02X "
            "(same as sign=0, rm=0x0), observed magnitude=0x%08X flags=0x%02X"
            % (
                sign, EXP_BIAS, SIG_ZERO, rm_code,
                reference_magnitude, reference_flags,
                observed_result & 0x7FFFFFFF, observed_flags,
            )
        )
