import cocotb
from cocotb.triggers import Timer


# Rounding mode encodings (legal modes only).
RM_RNE = 0x0
RM_RTZ = 0x1
RM_RDN = 0x2
RM_RUP = 0x3
RM_RMM = 0x4

MODE_NAMES = {
    RM_RNE: "RNE",
    RM_RTZ: "RTZ",
    RM_RDN: "RDN",
    RM_RUP: "RUP",
    RM_RMM: "RMM",
}

# Fixed stimulus: positive, exponent at the bias, leading one set, fraction
# zero (L = 0), guard set, round and sticky clear -> exact halfway tie.
SIGN_POS = 0
EXP_BIAS = 127
SIG_TIE_EVEN = 0x4000004

FLAGS_NX_ONLY = 0x01
LEGAL_FLAGS = (0x00, 0x01, 0x03, 0x05)

RESULT_KEPT = 0x3F800000       # fraction unchanged
RESULT_INCREMENTED = 0x3F800001  # fraction + 1 ulp

EXPECTED = {
    RM_RNE: (RESULT_KEPT, FLAGS_NX_ONLY),         # tie to even, L = 0 -> keep
    RM_RTZ: (RESULT_KEPT, FLAGS_NX_ONLY),         # never increments
    RM_RDN: (RESULT_KEPT, FLAGS_NX_ONLY),         # positive -> keep
    RM_RUP: (RESULT_INCREMENTED, FLAGS_NX_ONLY),  # positive and inexact -> increment
    RM_RMM: (RESULT_INCREMENTED, FLAGS_NX_ONLY),  # guard set -> increment
}


@cocotb.test()
async def test_fp_round_tie_even_fraction_per_mode(dut):
    """Positive halfway tie with even kept fraction: per-mode increment decision, NX only."""
    observed = {}

    for rm in (RM_RNE, RM_RTZ, RM_RDN, RM_RUP, RM_RMM):
        name = MODE_NAMES[rm]

        # Drive every input to a known legal value; only rm changes between steps.
        dut.sign.value = SIGN_POS
        dut.exp.value = EXP_BIAS
        dut.sig.value = SIG_TIE_EVEN
        dut.rm.value = rm

        await Timer(1, unit="ns")

        assert dut.result.value.is_resolvable, (
            "%s: expected a fully resolved result, observed %s" % (name, dut.result.value)
        )
        assert dut.flags.value.is_resolvable, (
            "%s: expected fully resolved flags, observed %s" % (name, dut.flags.value)
        )

        result = int(dut.result.value)
        flags = int(dut.flags.value)
        observed[rm] = (result, flags)

        exp_result, exp_flags = EXPECTED[rm]

        # Full comparison of both outputs.
        assert (result, flags) == (exp_result, exp_flags), (
            "fp_round(sign=0, exp=127, sig=0x%07X, rm=0x%X %s): "
            "expected result=0x%08X flags=0x%02X, observed result=0x%08X flags=0x%02X"
            % (SIG_TIE_EVEN, rm, name, exp_result, exp_flags, result, flags)
        )

        # Field-level checks on the result.
        sign_bit = (result >> 31) & 0x1
        exp_field = (result >> 23) & 0xFF
        fraction = result & 0x7FFFFF
        exp_fraction = exp_result & 0x7FFFFF

        assert sign_bit == 0x0, (
            "%s: expected result sign bit 0x0, observed 0x%X" % (name, sign_bit)
        )
        assert exp_field == EXP_BIAS, (
            "%s: expected exponent field 0x%02X (unchanged), observed 0x%02X"
            % (name, EXP_BIAS, exp_field)
        )
        assert fraction == exp_fraction, (
            "%s: expected fraction 0x%06X, observed 0x%06X" % (name, exp_fraction, fraction)
        )

        # Flag-level checks: NX only, inside the legal flag set.
        assert flags in LEGAL_FLAGS, (
            "%s: expected flags in legal set {0x00, 0x01, 0x03, 0x05}, observed 0x%02X"
            % (name, flags)
        )
        assert (flags >> 4) & 0x1 == 0x0, (
            "%s: expected NV = 0x0, observed flags=0x%02X" % (name, flags)
        )
        assert (flags >> 3) & 0x1 == 0x0, (
            "%s: expected DZ = 0x0, observed flags=0x%02X" % (name, flags)
        )
        assert (flags >> 2) & 0x1 == 0x0, (
            "%s: expected OF = 0x0, observed flags=0x%02X" % (name, flags)
        )
        assert (flags >> 1) & 0x1 == 0x0, (
            "%s: expected UF = 0x0, observed flags=0x%02X" % (name, flags)
        )
        assert flags & 0x1 == 0x1, (
            "%s: expected NX = 0x1, observed flags=0x%02X" % (name, flags)
        )

    # Modes must be distinguished on the result: RUP/RMM differ from RNE/RTZ/RDN.
    for inc_rm in (RM_RUP, RM_RMM):
        for keep_rm in (RM_RNE, RM_RTZ, RM_RDN):
            assert observed[inc_rm][0] != observed[keep_rm][0], (
                "expected %s result to differ from %s result, observed both 0x%08X"
                % (MODE_NAMES[inc_rm], MODE_NAMES[keep_rm], observed[inc_rm][0])
            )
            assert observed[inc_rm][0] - observed[keep_rm][0] == 0x1, (
                "expected %s result to be %s result plus 0x1, observed 0x%08X and 0x%08X"
                % (
                    MODE_NAMES[inc_rm],
                    MODE_NAMES[keep_rm],
                    observed[inc_rm][0],
                    observed[keep_rm][0],
                )
            )

    # Flags must be identical across all five modes.
    for rm in (RM_RTZ, RM_RDN, RM_RUP, RM_RMM):
        assert observed[rm][1] == observed[RM_RNE][1], (
            "expected %s flags equal to RNE flags 0x%02X, observed 0x%02X"
            % (MODE_NAMES[rm], observed[RM_RNE][1], observed[rm][1])
        )
