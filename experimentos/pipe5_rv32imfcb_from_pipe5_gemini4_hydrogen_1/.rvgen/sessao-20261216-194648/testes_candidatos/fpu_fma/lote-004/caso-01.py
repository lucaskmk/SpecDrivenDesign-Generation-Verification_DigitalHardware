import cocotb
from cocotb.triggers import Timer


OP_FADD = 0x0
OP_FSUB = 0x1
OP_FMUL = 0x2
OP_FMADD = 0x3
OP_FMSUB = 0x4
OP_FNMSUB = 0x5
OP_FNMADD = 0x6

RM_RNE = 0x0
RM_RTZ = 0x1
RM_RDN = 0x2
RM_RUP = 0x3
RM_RMM = 0x4

VALID_RMS = (RM_RNE, RM_RTZ, RM_RDN, RM_RUP, RM_RMM)

POS_ZERO = 0x00000000
NEG_ZERO = 0x80000000
POS_ONE = 0x3F800000
NEG_ONE = 0xBF800000
POS_ONE_HALF = 0x3FC00000
POS_TWO = 0x40000000
NEG_TWO = 0xC0000000
POS_THREE = 0x40400000
NEG_THREE = 0xC0400000
POS_THREE_HALF = 0x40600000
NEG_THREE_HALF = 0xC0600000


async def _drive_and_check(dut, label, a, b, c, op, rm, expected_result):
    dut.a.value = a
    dut.b.value = b
    dut.c.value = c
    dut.op.value = op
    dut.rm.value = rm

    await Timer(1, unit="ns")

    observed_result = int(dut.result.value)
    observed_flags = int(dut.fflags.value)

    assert observed_result == expected_result, (
        f"{label} (op=0x{op:X}, rm=0x{rm:X}, a=0x{a:08X}, b=0x{b:08X}, c=0x{c:08X}): "
        f"expected result 0x{expected_result:08X}, got 0x{observed_result:08X}"
    )
    assert observed_flags == 0x0, (
        f"{label} (op=0x{op:X}, rm=0x{rm:X}, a=0x{a:08X}, b=0x{b:08X}, c=0x{c:08X}): "
        f"expected fflags 0x0, got 0x{observed_flags:X}"
    )


@cocotb.test()
async def test_fpu_fma_signed_zero_rules(dut):
    """Verify IEEE 754-2008 binary32 signed-zero rules across all five valid rounding modes."""

    # 1. FMUL.S zero products: sign is a(31) XOR b(31) in all valid rounding modes.
    fmul_zero_cases = [
        ("FMUL.S +0.0 * +1.5", POS_ZERO, POS_ONE_HALF, POS_ZERO),
        ("FMUL.S +0.0 * -1.5", POS_ZERO, 0xBFC00000, NEG_ZERO),
        ("FMUL.S -0.0 * +1.5", NEG_ZERO, POS_ONE_HALF, NEG_ZERO),
        ("FMUL.S -0.0 * -1.5", NEG_ZERO, 0xBFC00000, POS_ZERO),
        ("FMUL.S +0.0 * +0.0", POS_ZERO, POS_ZERO, POS_ZERO),
        ("FMUL.S +0.0 * -0.0", POS_ZERO, NEG_ZERO, NEG_ZERO),
        ("FMUL.S -0.0 * +0.0", NEG_ZERO, POS_ZERO, NEG_ZERO),
        ("FMUL.S -0.0 * -0.0", NEG_ZERO, NEG_ZERO, POS_ZERO),
    ]
    for rm in VALID_RMS:
        for label, a, b, expected in fmul_zero_cases:
            await _drive_and_check(dut, label, a, b, POS_ZERO, OP_FMUL, rm, expected)

    # 2. Same-effective-sign zero addition and subtraction: preserve common sign in all modes.
    same_sign_zero_cases = [
        ("FADD.S +0.0 + +0.0", OP_FADD, POS_ZERO, POS_ZERO, POS_ZERO),
        ("FADD.S -0.0 + -0.0", OP_FADD, NEG_ZERO, NEG_ZERO, NEG_ZERO),
        ("FSUB.S +0.0 - -0.0", OP_FSUB, POS_ZERO, NEG_ZERO, POS_ZERO),
        ("FSUB.S -0.0 - +0.0", OP_FSUB, NEG_ZERO, POS_ZERO, NEG_ZERO),
    ]
    for rm in VALID_RMS:
        for label, op, a, b, expected in same_sign_zero_cases:
            await _drive_and_check(dut, label, a, b, POS_ZERO, op, rm, expected)

    # 3. Opposite-effective-sign zero combinations: -0.0 under RDN (0x2), +0.0 otherwise.
    opposite_sign_zero_cases = [
        ("FADD.S +0.0 + -0.0", OP_FADD, POS_ZERO, NEG_ZERO, POS_ZERO),
        ("FADD.S -0.0 + +0.0", OP_FADD, NEG_ZERO, POS_ZERO, POS_ZERO),
        ("FSUB.S +0.0 - +0.0", OP_FSUB, POS_ZERO, POS_ZERO, POS_ZERO),
        ("FSUB.S -0.0 - -0.0", OP_FSUB, NEG_ZERO, NEG_ZERO, POS_ZERO),
        ("FMADD.S (+0.0 * -1.0) + +0.0", OP_FMADD, POS_ZERO, NEG_ONE, POS_ZERO),
        ("FMSUB.S (+0.0 * +1.0) - +0.0", OP_FMSUB, POS_ZERO, POS_ONE, POS_ZERO),
        ("FNMSUB.S -(+0.0 * +1.0) + +0.0", OP_FNMSUB, POS_ZERO, POS_ONE, POS_ZERO),
        ("FNMADD.S -(+0.0 * -1.0) - +0.0", OP_FNMADD, POS_ZERO, NEG_ONE, POS_ZERO),
    ]
    for rm in VALID_RMS:
        expected = NEG_ZERO if rm == RM_RDN else POS_ZERO
        for label, op, a, b, c in opposite_sign_zero_cases:
            await _drive_and_check(dut, label, a, b, c, op, rm, expected)

    # 4. Exact cancellation of nonzero finite operands: -0.0 under RDN (0x2), +0.0 otherwise.
    cancellation_cases = [
        ("FADD.S +3.5 + -3.5", OP_FADD, POS_THREE_HALF, NEG_THREE_HALF, POS_ZERO),
        ("FADD.S -3.5 + +3.5", OP_FADD, NEG_THREE_HALF, POS_THREE_HALF, POS_ZERO),
        ("FSUB.S +3.5 - +3.5", OP_FSUB, POS_THREE_HALF, POS_THREE_HALF, POS_ZERO),
        ("FSUB.S -3.5 - -3.5", OP_FSUB, NEG_THREE_HALF, NEG_THREE_HALF, POS_ZERO),
        ("FMADD.S (+1.5 * +2.0) + -3.0", OP_FMADD, POS_ONE_HALF, POS_TWO, NEG_THREE),
        ("FMSUB.S (+1.5 * +2.0) - +3.0", OP_FMSUB, POS_ONE_HALF, POS_TWO, POS_THREE),
        ("FNMSUB.S -(+1.5 * +2.0) + +3.0", OP_FNMSUB, POS_ONE_HALF, POS_TWO, POS_THREE),
        ("FNMADD.S -(+1.5 * -2.0) - +3.0", OP_FNMADD, POS_ONE_HALF, NEG_TWO, POS_THREE),
    ]
    for rm in VALID_RMS:
        expected = NEG_ZERO if rm == RM_RDN else POS_ZERO
        for label, op, a, b, c in cancellation_cases:
            await _drive_and_check(dut, label, a, b, c, op, rm, expected)
