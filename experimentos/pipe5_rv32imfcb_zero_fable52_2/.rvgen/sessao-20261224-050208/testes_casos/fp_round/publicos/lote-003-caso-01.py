import cocotb
from cocotb.triggers import Timer


# Legal rounding mode codes (rm selector).
RM_RNE = 0x0
RM_RTZ = 0x1
RM_RDN = 0x2
RM_RUP = 0x3
RM_RMM = 0x4

# Focal stimulus: negative halfway tie in the normal range, even kept fraction.
# exp at the bias, leading one set, fraction all zero, guard set, round and sticky clear.
TIE_SIGN = 1
TIE_EXP = 127
TIE_SIG = 0x4000004

# Flag encodings: flags = NV & DZ & OF & UF & NX (bits 4..0).
FLAGS_NX_ONLY = 0x01
LEGAL_FLAG_VALUES = (0x00, 0x01, 0x03, 0x05)

# Kept magnitude (exponent field and fraction) without and with the one-ulp increment.
MAG_KEPT = 0x3F800000
MAG_INCREMENTED = 0x3F800001

# Expected full 32-bit result per legal mode with sign = 1.
EXPECTED_RESULT = {
    RM_RNE: 0xBF800000,  # tie to even, L = 0: keep
    RM_RTZ: 0xBF800000,  # never increments
    RM_RDN: 0xBF800001,  # toward minus infinity, negative inexact: increment magnitude
    RM_RUP: 0xBF800000,  # toward plus infinity, negative inexact: keep magnitude
    RM_RMM: 0xBF800001,  # tie away from zero: increment
}

# Values specified for the positive twin (sign = 0, same exp/sig) in the sign-independent modes.
POSITIVE_TWIN_MAGNITUDE = {
    RM_RNE: 0x3F800000,
    RM_RTZ: 0x3F800000,
    RM_RMM: 0x3F800001,
}
POSITIVE_TWIN_FLAGS = 0x01

MODE_NAMES = {
    RM_RNE: "RNE",
    RM_RTZ: "RTZ",
    RM_RDN: "RDN",
    RM_RUP: "RUP",
    RM_RMM: "RMM",
}


async def apply_vector(dut, sign, exp, sig, rm):
    """Drive every input port, wait one time step, return (result, flags)."""
    dut.sign.value = sign
    dut.exp.value = exp
    dut.sig.value = sig
    dut.rm.value = rm
    await Timer(1, unit="ns")
    return int(dut.result.value), int(dut.flags.value)


@cocotb.test()
async def test_fp_round_negative_tie_even_per_mode(dut):
    """Negative halfway tie (even kept fraction, normal range): per-mode increment with sign = 1."""
    # Initialize every input to a known legal value (no clock, no reset on this entity).
    dut.sign.value = TIE_SIGN
    dut.exp.value = TIE_EXP
    dut.sig.value = TIE_SIG
    dut.rm.value = RM_RNE
    await Timer(1, unit="ns")

    observed = {}

    for rm in (RM_RNE, RM_RTZ, RM_RDN, RM_RUP, RM_RMM):
        name = MODE_NAMES[rm]
        result, flags = await apply_vector(dut, TIE_SIGN, TIE_EXP, TIE_SIG, rm)
        observed[rm] = (result, flags)

        context = "fp_round(sign=1, exp=127, sig=0x%07X, rm=0x%X %s)" % (TIE_SIG, rm, name)

        # Full comparison of both outputs.
        expected_result = EXPECTED_RESULT[rm]
        assert result == expected_result, (
            "%s: expected result=0x%08X, observed result=0x%08X"
            % (context, expected_result, result)
        )
        assert flags == FLAGS_NX_ONLY, (
            "%s: expected flags=0x%02X (NX only), observed flags=0x%02X"
            % (context, FLAGS_NX_ONLY, flags)
        )

        # Sign is routed to result(31).
        sign_bit = (result >> 31) & 0x1
        assert sign_bit == 1, (
            "%s: expected result(31)=1, observed result(31)=%d" % (context, sign_bit)
        )

        # Exponent field unchanged (no rounding carry).
        exp_field = (result >> 23) & 0xFF
        assert exp_field == TIE_EXP, (
            "%s: expected exponent field=0x%02X, observed exponent field=0x%02X"
            % (context, TIE_EXP, exp_field)
        )

        # Flag invariants: NV, DZ, OF and UF zero, NX set, legal flag value.
        assert ((flags >> 4) & 0x1) == 0, (
            "%s: expected NV=0, observed flags=0x%02X" % (context, flags)
        )
        assert ((flags >> 3) & 0x1) == 0, (
            "%s: expected DZ=0, observed flags=0x%02X" % (context, flags)
        )
        assert ((flags >> 2) & 0x1) == 0, (
            "%s: expected OF=0, observed flags=0x%02X" % (context, flags)
        )
        assert ((flags >> 1) & 0x1) == 0, (
            "%s: expected UF=0, observed flags=0x%02X" % (context, flags)
        )
        assert (flags & 0x1) == 1, (
            "%s: expected NX=1, observed flags=0x%02X" % (context, flags)
        )
        assert flags in LEGAL_FLAG_VALUES, (
            "%s: expected flags in {0x00, 0x01, 0x03, 0x05}, observed flags=0x%02X"
            % (context, flags)
        )

    # Sign term of the directed modes: RDN increments, RUP keeps (mirror of the positive tie).
    rdn_mag = observed[RM_RDN][0] & 0x7FFFFFFF
    rup_mag = observed[RM_RUP][0] & 0x7FFFFFFF
    assert rdn_mag == MAG_INCREMENTED, (
        "RDN negative tie: expected magnitude=0x%08X, observed magnitude=0x%08X"
        % (MAG_INCREMENTED, rdn_mag)
    )
    assert rup_mag == MAG_KEPT, (
        "RUP negative tie: expected magnitude=0x%08X, observed magnitude=0x%08X"
        % (MAG_KEPT, rup_mag)
    )
    assert rdn_mag - rup_mag == 1, (
        "RDN vs RUP negative tie: expected RDN magnitude minus RUP magnitude=0x1, "
        "observed RDN=0x%08X RUP=0x%08X" % (rdn_mag, rup_mag)
    )

    # Sign-independent modes: magnitude and flags equal the positive twin's specified values.
    for rm in (RM_RNE, RM_RTZ, RM_RMM):
        name = MODE_NAMES[rm]
        result, flags = observed[rm]
        magnitude = result & 0x7FFFFFFF
        assert magnitude == POSITIVE_TWIN_MAGNITUDE[rm], (
            "%s negative tie: expected result(30 downto 0)=0x%08X (positive twin), "
            "observed 0x%08X" % (name, POSITIVE_TWIN_MAGNITUDE[rm], magnitude)
        )
        assert flags == POSITIVE_TWIN_FLAGS, (
            "%s negative tie: expected flags=0x%02X (positive twin), observed flags=0x%02X"
            % (name, POSITIVE_TWIN_FLAGS, flags)
        )
