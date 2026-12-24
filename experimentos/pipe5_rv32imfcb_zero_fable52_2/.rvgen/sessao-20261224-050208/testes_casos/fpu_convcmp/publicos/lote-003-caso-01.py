import cocotb
from cocotb.triggers import Timer


# Selector fields equivalent to the legal instruction `fclass.s a0, fa0`:
# funct7 = instr(31:25), funct3 = instr(14:12), rs2_field = instr(24:20).
FUNCT7_FMV_FCLASS_GROUP = 0x70
FUNCT3_FCLASS = 0x1
RS2_FIELD_FCLASS = 0x00

# Negative subnormal: sign set, exponent field zero, non-zero fraction with
# several bits set (neither the minimum 0x80000001 nor the maximum 0x807FFFFF).
OPERAND_A = 0x8012C4A7

# Standard distinguishable junk on the inputs FCLASS.S does not use.
JUNK_B = 0x5A5A5A5A
JUNK_INT_IN = 0xC3C3C3C3
JUNK_RM = 0x1  # non-zero legal rounding-mode code (RTZ)

NEG_SUBNORMAL_CLASS_BIT = 2
EXPECTED_RESULT = 1 << NEG_SUBNORMAL_CLASS_BIT  # 0x00000004
EXPECTED_FLAGS = 0x00


def read_resolved(signal, name):
    """Read a public output port as an integer, requiring only 0/1 values."""
    value = signal.value
    assert value.is_resolvable, (
        "%s: expected a fully resolved 0/1 value, observed %s" % (name, str(value))
    )
    return int(value)


@cocotb.test()
async def test_fclass_negative_subnormal(dut):
    """FCLASS.S of a negative subnormal sets only class bit 2 and no flags."""
    # Sanity of the stimulus itself: it must be a negative subnormal word.
    assert (OPERAND_A >> 31) & 0x1 == 0x1, (
        "stimulus sign: expected 0x1, observed 0x%X" % ((OPERAND_A >> 31) & 0x1)
    )
    assert (OPERAND_A >> 23) & 0xFF == 0x00, (
        "stimulus exponent field: expected 0x00, observed 0x%02X"
        % ((OPERAND_A >> 23) & 0xFF)
    )
    assert OPERAND_A & 0x007FFFFF not in (0x000000, 0x000001, 0x7FFFFF), (
        "stimulus fraction: expected an interior non-zero subnormal fraction, "
        "observed 0x%06X" % (OPERAND_A & 0x007FFFFF)
    )

    # Drive every input port with known 0/1 values (purely combinational DUT).
    dut.funct7.value = FUNCT7_FMV_FCLASS_GROUP
    dut.funct3.value = FUNCT3_FCLASS
    dut.rs2_field.value = RS2_FIELD_FCLASS
    dut.rm.value = JUNK_RM
    dut.a.value = OPERAND_A
    dut.b.value = JUNK_B
    dut.int_in.value = JUNK_INT_IN

    await Timer(1, unit="ns")

    result = read_resolved(dut.result, "result")
    flags = read_resolved(dut.flags, "flags")

    # Upper 22 bits must be zero.
    upper = result >> 10
    assert upper == 0x000000, (
        "FCLASS.S a=0x%08X: expected result(31:10)=0x000000, observed 0x%06X "
        "(result=0x%08X)" % (OPERAND_A, upper, result)
    )

    # Exactly one bit set within bits 9..0.
    low = result & 0x3FF
    ones = bin(low).count("1")
    assert ones == 1, (
        "FCLASS.S a=0x%08X: expected exactly 1 class bit set in result(9:0), "
        "observed %d bits set (result(9:0)=0x%03X)" % (OPERAND_A, ones, low)
    )

    # That one bit is the negative-subnormal class bit (bit 2).
    assert (result >> NEG_SUBNORMAL_CLASS_BIT) & 0x1 == 0x1, (
        "FCLASS.S a=0x%08X: expected negative-subnormal class bit 2 = 0x1, "
        "observed 0x%X (result=0x%08X)"
        % (OPERAND_A, (result >> NEG_SUBNORMAL_CLASS_BIT) & 0x1, result)
    )

    # Not a raw copy of a, and not taken from the unused inputs.
    assert result != OPERAND_A, (
        "FCLASS.S: expected class mask 0x%08X, observed raw copy of a 0x%08X"
        % (EXPECTED_RESULT, result)
    )
    assert result != JUNK_B, (
        "FCLASS.S: expected class mask 0x%08X, observed b junk 0x%08X"
        % (EXPECTED_RESULT, result)
    )
    assert result != JUNK_INT_IN, (
        "FCLASS.S: expected class mask 0x%08X, observed int_in junk 0x%08X"
        % (EXPECTED_RESULT, result)
    )

    # Flags: bits 3..1 are always zero, and FCLASS.S never sets any flag.
    assert (flags >> 1) & 0x7 == 0x0, (
        "FCLASS.S a=0x%08X: expected flags(3:1)=0x0, observed 0x%X (flags=0x%02X)"
        % (OPERAND_A, (flags >> 1) & 0x7, flags)
    )

    # Full comparison of both outputs.
    observed = (result, flags)
    expected = (EXPECTED_RESULT, EXPECTED_FLAGS)
    assert observed == expected, (
        "FCLASS.S a=0x%08X (negative subnormal): expected result=0x%08X "
        "flags=0x%02X, observed result=0x%08X flags=0x%02X"
        % (OPERAND_A, expected[0], expected[1], observed[0], observed[1])
    )
