import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_int_alu_zicond_zero_condition(dut):
    """With op_b zero, CZERO_EQZ returns zero and CZERO_NEZ returns op_a."""
    op_a = 0x12345678
    op_b = 0x00000000

    # (name, alu_op code, expected result) for a zero condition operand.
    cases = (
        ("CZERO_EQZ", 0x23, 0x00000000),
        ("CZERO_NEZ", 0x24, op_a),
    )

    # Operands stay constant; only the selector changes between checks.
    dut.op_a.value = op_a
    dut.op_b.value = op_b

    for name, alu_op, expected in cases:
        dut.alu_op.value = alu_op
        await Timer(1, unit="ns")

        observed = dut.result.value
        context = f"{name} op_a=0x{op_a:08X} op_b=0x{op_b:08X}"

        bits = str(observed)
        assert all(bit in "01" for bit in bits), (
            f"{context}: expected only 0/1 bits in result "
            f"(0x{expected:08X}), observed {bits}"
        )

        observed_int = int(observed)
        assert observed_int == expected, (
            f"{context}: expected 0x{expected:08X}, "
            f"observed 0x{observed_int:08X}"
        )
