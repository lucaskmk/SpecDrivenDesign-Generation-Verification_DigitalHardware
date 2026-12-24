import cocotb
from cocotb.triggers import Timer


# Legal rounding-mode codes: RNE, RTZ, RDN, RUP, RMM
LEGAL_ROUNDING_MODES = (
    (0x0, "RNE"),
    (0x1, "RTZ"),
    (0x2, "RDN"),
    (0x3, "RUP"),
    (0x4, "RMM"),
)

EXACT_ONE_EXP = 127          # biased exponent equal to the bias
EXACT_ONE_SIG = 0x4000000    # leading one only; fraction, guard, round, sticky all zero
EXACT_ONE_MAGNITUDE = 0x3F800000  # packed exponent field and fraction of 1.0
LEGAL_FLAG_VALUES = (0x00, 0x01, 0x03, 0x05)


async def apply_vector(dut, sign, exp, sig, rm):
    """Drive every input port, wait one time step and return (result, flags)."""
    dut.sign.value = sign
    dut.exp.value = exp
    dut.sig.value = sig
    dut.rm.value = rm
    await Timer(1, unit="ns")
    return int(dut.result.value), int(dut.flags.value)


@cocotb.test()
async def test_fp_round_sign_routing_exact_normal(dut):
    """Sign routing on an exact normal value: sign goes to result bit 31, magnitude and flags unchanged."""
    for rm_code, rm_name in LEGAL_ROUNDING_MODES:
        observed = {}

        for sign in (0, 1):
            result, flags = await apply_vector(
                dut, sign, EXACT_ONE_EXP, EXACT_ONE_SIG, rm_code
            )
            observed[sign] = (result, flags)

            context = "fp_round(sign=%d, exp=127, sig=0x4000000, rm=0x%X %s)" % (
                sign, rm_code, rm_name
            )

            # Flag invariants: NV and DZ always zero, only legal flag patterns.
            assert (flags >> 4) & 0x1 == 0, (
                "%s: expected NV flag 0, observed flags=0x%02X" % (context, flags)
            )
            assert (flags >> 3) & 0x1 == 0, (
                "%s: expected DZ flag 0, observed flags=0x%02X" % (context, flags)
            )
            assert flags in LEGAL_FLAG_VALUES, (
                "%s: expected flags in (0x00, 0x01, 0x03, 0x05), observed flags=0x%02X"
                % (context, flags)
            )

            # Sign bit follows the sign input.
            observed_sign = (result >> 31) & 0x1
            assert observed_sign == sign, (
                "%s: expected result sign bit %d, observed %d (result=0x%08X)"
                % (context, sign, observed_sign, result)
            )

            # Magnitude is the exact packed value of one.
            observed_magnitude = result & 0x7FFFFFFF
            assert observed_magnitude == EXACT_ONE_MAGNITUDE, (
                "%s: expected magnitude bits 0x%08X, observed 0x%08X (result=0x%08X)"
                % (context, EXACT_ONE_MAGNITUDE, observed_magnitude, result)
            )

            # Full comparison of both outputs.
            expected_result = (sign << 31) | EXACT_ONE_MAGNITUDE
            expected = (expected_result, 0x00)
            assert (result, flags) == expected, (
                "%s: expected result=0x%08X flags=0x%02X, "
                "observed result=0x%08X flags=0x%02X"
                % (context, expected[0], expected[1], result, flags)
            )

        # Negative twin versus positive baseline: same magnitude and same flags.
        pos_result, pos_flags = observed[0]
        neg_result, neg_flags = observed[1]

        assert (neg_result & 0x7FFFFFFF) == (pos_result & 0x7FFFFFFF), (
            "fp_round(exp=127, sig=0x4000000, rm=0x%X %s): expected identical magnitude "
            "for both signs, observed positive=0x%08X negative=0x%08X"
            % (rm_code, rm_name, pos_result & 0x7FFFFFFF, neg_result & 0x7FFFFFFF)
        )
        assert neg_flags == pos_flags, (
            "fp_round(exp=127, sig=0x4000000, rm=0x%X %s): expected identical flags "
            "for both signs, observed positive=0x%02X negative=0x%02X"
            % (rm_code, rm_name, pos_flags, neg_flags)
        )
        assert neg_result == (pos_result | 0x80000000), (
            "fp_round(exp=127, sig=0x4000000, rm=0x%X %s): expected negative result "
            "0x%08X (positive twin with sign bit set), observed 0x%08X"
            % (rm_code, rm_name, pos_result | 0x80000000, neg_result)
        )
