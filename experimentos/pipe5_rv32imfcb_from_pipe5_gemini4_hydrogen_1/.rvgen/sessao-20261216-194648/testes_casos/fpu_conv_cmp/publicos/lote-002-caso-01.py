import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fpu_conv_cmp_fclass_categories(dut):
    """Verify FCLASS.S one-hot classification across all ten binary32 classes."""
    op_fclass = 0xC
    rm_default = 0x0
    fixed_b = 0xA55A1234

    vectors = [
        (0xFF800000, 0x00000001, "negative infinity"),
        (0xC1240000, 0x00000002, "negative normal"),
        (0x80000001, 0x00000004, "negative subnormal"),
        (0x80000000, 0x00000008, "negative zero"),
        (0x00000000, 0x00000010, "positive zero"),
        (0x00000001, 0x00000020, "positive subnormal"),
        (0x41240000, 0x00000040, "positive normal"),
        (0x7F800000, 0x00000080, "positive infinity"),
        (0x7F800001, 0x00000100, "positive sNaN low payload"),
        (0xFFA00000, 0x00000100, "negative sNaN high payload"),
        (0xFF800001, 0x00000100, "negative sNaN low payload"),
        (0x7FBFFFFF, 0x00000100, "positive sNaN full payload"),
        (0x7FC00000, 0x00000200, "positive canonical qNaN"),
        (0xFFC00001, 0x00000200, "negative qNaN low payload"),
        (0xFFE00000, 0x00000200, "negative qNaN high payload"),
        (0x7FFFFFFF, 0x00000200, "positive qNaN full payload"),
    ]

    dut.op.value = op_fclass
    dut.rm.value = rm_default
    dut.b.value = fixed_b

    for operand_a, expected_mask, label in vectors:
        dut.a.value = operand_a
        await Timer(1, unit="ns")

        observed_result = int(dut.result.value)
        observed_fflags = int(dut.fflags.value)

        assert observed_result == expected_mask, (
            f"FCLASS.S result mismatch for {label} (a=0x{operand_a:08X}): "
            f"expected 0x{expected_mask:08X}, got 0x{observed_result:08X}"
        )
        assert observed_fflags == 0x00, (
            f"FCLASS.S fflags mismatch for {label} (a=0x{operand_a:08X}): "
            f"expected 0x00, got 0x{observed_fflags:02X}"
        )
