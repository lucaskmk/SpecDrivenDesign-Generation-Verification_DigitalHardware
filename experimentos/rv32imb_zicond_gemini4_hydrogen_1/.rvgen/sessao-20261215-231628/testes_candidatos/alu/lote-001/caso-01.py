import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_wraparound(dut):
    """Verify 32-bit modular wrap-around on combinational ADD when carry-out occurs."""
    max_u32 = (1 << 32) - 1
    operand_a = max_u32
    operand_b = 5

    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.alu_op.value = 0

    await Timer(1, unit="ns")

    expected = (operand_a + operand_b) % (1 << 32)
    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD wrap-around mismatch: expected {expected}, got {observed}"
    )
