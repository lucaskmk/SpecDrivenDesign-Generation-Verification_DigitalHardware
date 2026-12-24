import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_int_alu_single_bit_ops_addressed_bit_initially_zero(dut):
    """BCLR, BEXT, BINV and BSET when the addressed bit of op_a is 0."""
    # Bit 13 of op_a is 0, while its neighbours (bits 12 and 14) are 1.
    op_a = 0x1234D678
    op_b = 0x0000000D

    # (name, alu_op, expected result)
    vectors = (
        ("BCLR", 0x1F, 0x1234D678),  # Bit already 0: op_a unchanged
        ("BEXT", 0x20, 0x00000000),  # Extracted bit is 0
        ("BINV", 0x21, 0x1234F678),  # Only bit 13 changes to 1
        ("BSET", 0x22, 0x1234F678),  # Only bit 13 changes to 1
    )

    # The operand pair stays constant; only the selector changes.
    dut.op_a.value = op_a
    dut.op_b.value = op_b

    for name, alu_op, expected in vectors:
        dut.alu_op.value = alu_op
        await Timer(1, unit="ns")

        observed = dut.result.value
        context = (
            f"{name} alu_op=0x{alu_op:02X} "
            f"op_a=0x{op_a:08X} op_b=0x{op_b:08X}"
        )

        assert set(str(observed)) <= {"0", "1"}, (
            f"{context}: expected 0x{expected:08X} with only 0 and 1 values, "
            f"observed {observed}"
        )

        observed_int = int(observed)
        assert observed_int == expected, (
            f"{context}: expected 0x{expected:08X}, "
            f"observed 0x{observed_int:08X}"
        )
