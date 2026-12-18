import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fpu_fma_two_operand_c_isolation(dut):
    """Verify FADD.S, FSUB.S, and FMUL.S ignore operand c across special values."""
    a_val = 0x40400000  # 3.0 (exact normal finite)
    b_val = 0x40800000  # 4.0 (exact normal finite)
    rm_rne = 0x0

    operations = (
        (0x0, "FADD.S", 0x40E00000),  # 3.0 + 4.0 = 7.0
        (0x1, "FSUB.S", 0xBF800000),  # 3.0 - 4.0 = -1.0
        (0x2, "FMUL.S", 0x41400000),  # 3.0 * 4.0 = 12.0
    )

    inactive_c_cases = (
        ("zero", 0x00000000),
        ("finite", 0x42C80000),  # 100.0
        ("pos_inf", 0x7F800000),
        ("qnan", 0x7FC00000),
        ("snan", 0x7F800001),
    )

    for op_code, op_name, expected_result in operations:
        dut.a.value = a_val
        dut.b.value = b_val
        dut.c.value = 0x00000000
        dut.op.value = op_code
        dut.rm.value = rm_rne
        await Timer(1, unit="ns")

        baseline_result = int(dut.result.value)
        baseline_fflags = int(dut.fflags.value)
        assert baseline_result == expected_result, (
            f"{op_name} baseline result mismatch with c=0x00000000: "
            f"expected 0x{expected_result:08X}, got 0x{baseline_result:08X}"
        )
        assert baseline_fflags == 0x00, (
            f"{op_name} baseline fflags mismatch with c=0x00000000: "
            f"expected 0x00, got 0x{baseline_fflags:02X}"
        )

        for c_label, c_val in inactive_c_cases:
            dut.a.value = a_val
            dut.b.value = b_val
            dut.c.value = c_val
            dut.op.value = op_code
            dut.rm.value = rm_rne
            await Timer(1, unit="ns")

            observed_result = int(dut.result.value)
            observed_fflags = int(dut.fflags.value)
            assert observed_result == baseline_result, (
                f"{op_name} result changed for inactive c ({c_label}=0x{c_val:08X}): "
                f"expected 0x{baseline_result:08X}, got 0x{observed_result:08X}"
            )
            assert observed_fflags == 0x00, (
                f"{op_name} fflags non-zero for inactive c ({c_label}=0x{c_val:08X}): "
                f"expected 0x00, got 0x{observed_fflags:02X}"
            )
