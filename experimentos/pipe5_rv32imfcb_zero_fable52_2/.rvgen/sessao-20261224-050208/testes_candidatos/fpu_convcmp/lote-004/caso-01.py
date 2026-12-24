import cocotb
from cocotb.triggers import Timer


FUNCT7_CMP = 0x50      # comparison group (FEQ.S / FLT.S / FLE.S)
FUNCT3_FLT = 0x1       # less-than selector
RS2_FIELD = 0x00       # ignored in the comparison group
RM_UNUSED = 0x1        # non-zero legal code; unused by comparisons
A_VALUE = 0x3FC00000   # +1.5 (positive normal)
B_VALUE = 0x40200000   # +2.5 (positive normal, strictly greater than a)
INT_JUNK = 0xC3C3C3C3  # distinguishable junk on the unused integer input

EXPECTED_RESULT = 0x00000001
EXPECTED_FLAGS = 0x00


def _resolved_int(signal, name, width_hex_digits):
    """Read a port, requiring every bit to be resolved to 0/1."""
    value = signal.value
    assert value.is_resolvable, (
        "%s must be fully resolved to 0/1 after settling: expected a 0x%s-digit "
        "hexadecimal value, observed %s" % (name, width_hex_digits, str(value))
    )
    return int(value)


@cocotb.test()
async def test_flt_ordinary_less_than_true(dut):
    """FLT.S with normal operands 1.5 < 2.5 gives result 1 and no flags."""
    dut.funct7.value = FUNCT7_CMP
    dut.funct3.value = FUNCT3_FLT
    dut.rs2_field.value = RS2_FIELD
    dut.rm.value = RM_UNUSED
    dut.a.value = A_VALUE
    dut.b.value = B_VALUE
    dut.int_in.value = INT_JUNK

    await Timer(1, unit="ns")

    result = _resolved_int(dut.result, "result", "8")
    flags = _resolved_int(dut.flags, "flags", "2")

    assert (result & 0x1) == 0x1, (
        "FLT.S a=0x%08X b=0x%08X: expected result bit 0 = 0x1, observed "
        "result=0x%08X" % (A_VALUE, B_VALUE, result)
    )
    assert (result >> 1) == 0x00000000, (
        "FLT.S a=0x%08X b=0x%08X: expected result bits 31..1 = 0x00000000, "
        "observed result=0x%08X" % (A_VALUE, B_VALUE, result)
    )
    assert result == EXPECTED_RESULT, (
        "FLT.S a=0x%08X b=0x%08X: expected result=0x%08X, observed result=0x%08X"
        % (A_VALUE, B_VALUE, EXPECTED_RESULT, result)
    )

    assert result != A_VALUE, (
        "FLT.S result must be the predicate, not operand a: expected 0x%08X, "
        "observed 0x%08X" % (EXPECTED_RESULT, result)
    )
    assert result != B_VALUE, (
        "FLT.S result must be the predicate, not operand b: expected 0x%08X, "
        "observed 0x%08X" % (EXPECTED_RESULT, result)
    )
    assert result != INT_JUNK, (
        "FLT.S result must be the predicate, not int_in: expected 0x%08X, "
        "observed 0x%08X" % (EXPECTED_RESULT, result)
    )

    assert ((flags >> 1) & 0x7) == 0x0, (
        "FLT.S flags bits 3..1 (DZ, OF, UF): expected 0x0, observed flags=0x%02X"
        % flags
    )
    assert ((flags >> 4) & 0x1) == 0x0, (
        "FLT.S with non-NaN operands, NV: expected 0x0, observed flags=0x%02X"
        % flags
    )
    assert (flags & 0x1) == 0x0, (
        "FLT.S NX: expected 0x0, observed flags=0x%02X" % flags
    )
    assert flags == EXPECTED_FLAGS, (
        "FLT.S a=0x%08X b=0x%08X: expected flags=0x%02X, observed flags=0x%02X"
        % (A_VALUE, B_VALUE, EXPECTED_FLAGS, flags)
    )
