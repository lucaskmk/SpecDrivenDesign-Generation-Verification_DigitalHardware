import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_selector_decoding_assigned_ops(dut):
    """With constant operands, alu_op alone selects the operation on result."""
    operand_a = 0xF0000F0C
    operand_b = 0x000000A4

    # (operation, alu_op, required result for the constant operand pair)
    cases = (
        ("ADD", 0x0, 0xF0000FB0),
        ("SUB", 0x8, 0xF0000E68),
        ("SLL", 0x1, 0x0000F0C0),
        ("SLT", 0x2, 0x00000001),
        ("SLTU", 0x3, 0x00000000),
        ("XOR", 0x4, 0xF0000FA8),
        ("SRL", 0x5, 0x0F0000F0),
        ("SRA", 0xD, 0xFF0000F0),
        ("OR", 0x6, 0xF0000FAC),
        ("AND", 0x7, 0x00000004),
    )

    # Operands are driven once; only alu_op changes after the ADD baseline.
    dut.operand_a.value = operand_a
    dut.operand_b.value = operand_b

    seen = {}
    for name, alu_op, expected in cases:
        dut.alu_op.value = alu_op
        await Timer(1, unit="ns")

        observed = int(dut.result.value)
        assert observed == expected, (
            f"{name} alu_op=0x{alu_op:X} operand_a=0x{operand_a:08X} "
            f"operand_b=0x{operand_b:08X}: expected 0x{expected:08X}, "
            f"observed 0x{observed:08X}"
        )

        assert observed not in seen, (
            f"{name} alu_op=0x{alu_op:X} operand_a=0x{operand_a:08X} "
            f"operand_b=0x{operand_b:08X}: expected a result distinct from "
            f"every other assigned operation, observed 0x{observed:08X}, "
            f"already produced by {seen.get(observed)}"
        )
        seen[observed] = name
