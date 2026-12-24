import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fmv_x_w_raw_copy_snan(dut):
    """FMV.X.W: result is operand a copied bit for bit (sNaN not canonicalized), flags zero."""
    # Negative signaling NaN with a non-trivial payload (quiet bit 22 clear).
    a_val = 0xFF9234AB
    b_val = 0x5A5A5A5A
    int_val = 0xC3C3C3C3

    # Stimulus sanity: a is an sNaN and the three data patterns are mutually distinct.
    assert (a_val >> 23) & 0xFF == 0xFF, "stimulus error: exponent of a must be 0xFF"
    assert a_val & 0x007FFFFF != 0, "stimulus error: fraction of a must be non-zero"
    assert (a_val >> 22) & 0x1 == 0x0, "stimulus error: quiet bit of a must be 0x0"
    assert len({a_val, b_val, int_val}) == 3, "stimulus error: data patterns must differ"

    dut.funct7.value = 0x70
    dut.funct3.value = 0x0
    dut.rs2_field.value = 0x00
    dut.rm.value = 0x3
    dut.a.value = a_val
    dut.b.value = b_val
    dut.int_in.value = int_val

    await Timer(1, unit="ns")

    result = int(dut.result.value)
    flags = int(dut.flags.value)

    assert result == a_val, (
        "FMV.X.W a=0x%08X: expected result=0x%08X, observed result=0x%08X"
        % (a_val, a_val, result)
    )
    assert flags == 0x00, (
        "FMV.X.W a=0x%08X: expected flags=0x00, observed flags=0x%02X"
        % (a_val, flags)
    )

    # Explicit sub-checks for diagnosis.
    assert (result >> 31) & 0x1 == 0x1, (
        "FMV.X.W: expected sign bit 0x1 preserved, observed 0x%X" % ((result >> 31) & 0x1)
    )
    assert (result >> 22) & 0x1 == 0x0, (
        "FMV.X.W: expected quiet bit 0x0 (no canonicalization), observed 0x%X"
        % ((result >> 22) & 0x1)
    )
    assert result & 0x007FFFFF == a_val & 0x007FFFFF, (
        "FMV.X.W: expected payload 0x%06X, observed 0x%06X"
        % (a_val & 0x007FFFFF, result & 0x007FFFFF)
    )
    assert result != 0x7FC00000, (
        "FMV.X.W: result must not be canonical NaN 0x7FC00000, observed 0x%08X" % result
    )
    assert result != b_val, (
        "FMV.X.W: result must not equal b junk 0x%08X, observed 0x%08X" % (b_val, result)
    )
    assert result != int_val, (
        "FMV.X.W: result must not equal int_in junk 0x%08X, observed 0x%08X"
        % (int_val, result)
    )
    assert (flags >> 4) & 0x1 == 0x0, (
        "FMV.X.W: expected NV=0x0, observed 0x%X" % ((flags >> 4) & 0x1)
    )
    assert flags & 0x1 == 0x0, (
        "FMV.X.W: expected NX=0x0, observed 0x%X" % (flags & 0x1)
    )
    assert (flags >> 1) & 0x7 == 0x0, (
        "FMV.X.W: expected flags bits 3..1 = 0x0, observed 0x%X" % ((flags >> 1) & 0x7)
    )
