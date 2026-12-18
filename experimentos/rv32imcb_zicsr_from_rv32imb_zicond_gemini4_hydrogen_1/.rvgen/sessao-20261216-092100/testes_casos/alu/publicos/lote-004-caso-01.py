import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_bitwise_and(dut):
    """Verify combinational bitwise AND across all four input bit-pair combinations."""
    operand_a = 0xF0F000FF
    operand_b = 0x00FF000F

    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.alu_op.value = 0x09

    await Timer(1, unit="ns")

    expected = operand_a & operand_b
    observed = int(dut.result.value)

    assert observed == expected, (
        f"AND mismatch: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
    assert observed != operand_a, (
        f"AND output 0x{observed:08X} unexpectedly equals operand a 0x{operand_a:08X}"
    )
    assert observed != operand_b, (
        f"AND output 0x{observed:08X} unexpectedly equals operand b 0x{operand_b:08X}"
    )
    assert observed != ((operand_a + operand_b) & 0xFFFFFFFF), (
        f"AND output 0x{observed:08X} collapsed with modular addition"
    )
    assert observed != ((operand_a - operand_b) & 0xFFFFFFFF), (
        f"AND output 0x{observed:08X} collapsed with modular subtraction"
    )
    assert observed != (operand_a | operand_b), (
        f"AND output 0x{observed:08X} collapsed with bitwise OR"
    )
    assert observed != (operand_a ^ operand_b), (
        f"AND output 0x{observed:08X} collapsed with bitwise XOR"
    )
