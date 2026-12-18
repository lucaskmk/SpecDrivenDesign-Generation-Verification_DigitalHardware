import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fpu_fma_op_decoding(dut):
    """Verify combinational decoding across all eight op encodings in RNE mode."""
    operand_a = 0x40400000  # 3.0
    operand_b = 0x40800000  # 4.0
    operand_c = 0x40000000  # 2.0
    rm_rne = 0x0

    cases = [
        (0x0, 0x40E00000, "FADD.S"),
        (0x1, 0xBF800000, "FSUB.S"),
        (0x2, 0x41400000, "FMUL.S"),
        (0x3, 0x41600000, "FMADD.S"),
        (0x4, 0x41200000, "FMSUB.S"),
        (0x5, 0xC1200000, "FNMSUB.S"),
        (0x6, 0xC1600000, "FNMADD.S"),
        (0x7, 0x7FC00000, "RESERVED"),
    ]

    for op_code, expected_result, mnemonic in cases:
        dut.a.value = operand_a
        dut.b.value = operand_b
        dut.c.value = operand_c
        dut.op.value = op_code
        dut.rm.value = rm_rne

        await Timer(1, unit="ns")

        observed_result = int(dut.result.value)
        observed_fflags = int(dut.fflags.value)

        assert observed_result == expected_result, (
            f"{mnemonic} (op=0x{op_code:X}) result mismatch: "
            f"expected 0x{expected_result:08X}, got 0x{observed_result:08X}"
        )
        assert observed_fflags == 0x00, (
            f"{mnemonic} (op=0x{op_code:X}) fflags mismatch: "
            f"expected 0x00, got 0x{observed_fflags:02X}"
        )
