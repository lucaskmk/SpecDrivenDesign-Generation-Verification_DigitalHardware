import cocotb
from cocotb.triggers import Timer


# FMV.W.X selector fields (fmv.w.x fd, xs1): funct7 = 0x78, funct3 = 0x0, rs2 = 0x00
FMV_W_X_FUNCT7 = 0x78
FMV_W_X_FUNCT3 = 0x0
FMV_W_X_RS2 = 0x00

# Negative signaling NaN with a non-trivial payload:
# sign = 1, exponent = 0xFF, quiet bit (bit 22) = 0, payload = 0x212345
INT_PATTERN = 0xFFA12345

JUNK_A = 0xA5A5A5A5
JUNK_B = 0x5A5A5A5A
RM_NONZERO_LEGAL = 0x3  # RUP, unused by FMV.W.X

CANONICAL_NAN = 0x7FC00000


@cocotb.test()
async def test_fmv_w_x_raw_copy_of_int_in(dut):
    """FMV.W.X: result is int_in copied bit for bit, flags are all zero."""
    # Sanity of the chosen stimulus (pure Python, no DUT access)
    assert (INT_PATTERN >> 31) & 0x1 == 0x1, "stimulus must have the sign bit set"
    assert (INT_PATTERN >> 23) & 0xFF == 0xFF, "stimulus must have exponent 0xFF"
    assert (INT_PATTERN >> 22) & 0x1 == 0x0, "stimulus must be a signaling NaN"
    assert INT_PATTERN & 0x3FFFFF != 0x0, "stimulus must carry a non-zero payload"
    assert len({INT_PATTERN, JUNK_A, JUNK_B, CANONICAL_NAN}) == 4, (
        "int_in, a junk, b junk and canonical NaN must be mutually distinct"
    )

    # Drive every input port with a known value; no clock, no reset.
    dut.funct7.value = FMV_W_X_FUNCT7
    dut.funct3.value = FMV_W_X_FUNCT3
    dut.rs2_field.value = FMV_W_X_RS2
    dut.rm.value = RM_NONZERO_LEGAL
    dut.a.value = JUNK_A
    dut.b.value = JUNK_B
    dut.int_in.value = INT_PATTERN

    await Timer(1, unit="ns")

    assert dut.result.value.is_resolvable, (
        "FMV.W.X: result must be fully driven 0/1, observed %s" % str(dut.result.value)
    )
    assert dut.flags.value.is_resolvable, (
        "FMV.W.X: flags must be fully driven 0/1, observed %s" % str(dut.flags.value)
    )

    result = int(dut.result.value)
    flags = int(dut.flags.value)

    # Full 32-bit raw copy
    assert result == INT_PATTERN, (
        "FMV.W.X int_in=0x%08X a=0x%08X b=0x%08X rm=0x%X: expected result=0x%08X, "
        "observed result=0x%08X"
        % (INT_PATTERN, JUNK_A, JUNK_B, RM_NONZERO_LEGAL, INT_PATTERN, result)
    )

    # Field-by-field witnesses: sign, exponent, quiet bit and payload unchanged
    assert (result >> 31) & 0x1 == 0x1, (
        "FMV.W.X: expected sign bit 0x1, observed 0x%X" % ((result >> 31) & 0x1)
    )
    assert (result >> 23) & 0xFF == 0xFF, (
        "FMV.W.X: expected exponent field 0xFF, observed 0x%02X"
        % ((result >> 23) & 0xFF)
    )
    assert (result >> 22) & 0x1 == 0x0, (
        "FMV.W.X: expected quiet bit 0x0 (sNaN not quieted), observed 0x%X"
        % ((result >> 22) & 0x1)
    )
    assert result & 0x3FFFFF == INT_PATTERN & 0x3FFFFF, (
        "FMV.W.X: expected payload 0x%06X, observed 0x%06X"
        % (INT_PATTERN & 0x3FFFFF, result & 0x3FFFFF)
    )

    # The source must be int_in, not an FP operand, and not a canonicalized NaN
    assert result != JUNK_A, (
        "FMV.W.X: result 0x%08X equals the a junk 0x%08X; expected int_in 0x%08X"
        % (result, JUNK_A, INT_PATTERN)
    )
    assert result != JUNK_B, (
        "FMV.W.X: result 0x%08X equals the b junk 0x%08X; expected int_in 0x%08X"
        % (result, JUNK_B, INT_PATTERN)
    )
    assert result != CANONICAL_NAN, (
        "FMV.W.X: result 0x%08X is the canonical NaN; expected raw int_in 0x%08X"
        % (result, INT_PATTERN)
    )

    # Flags: all zero (NV, DZ, OF, UF, NX)
    assert flags == 0x00, (
        "FMV.W.X int_in=0x%08X: expected flags=0x00, observed flags=0x%02X"
        % (INT_PATTERN, flags)
    )
    assert (flags >> 4) & 0x1 == 0x0, (
        "FMV.W.X: expected NV=0x0, observed 0x%X" % ((flags >> 4) & 0x1)
    )
    assert (flags >> 1) & 0x7 == 0x0, (
        "FMV.W.X: expected DZ/OF/UF=0x0, observed 0x%X" % ((flags >> 1) & 0x7)
    )
    assert flags & 0x1 == 0x0, (
        "FMV.W.X: expected NX=0x0, observed 0x%X" % (flags & 0x1)
    )
