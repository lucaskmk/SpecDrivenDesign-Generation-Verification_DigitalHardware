import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_lui_alu_op(dut):
    """Verify combinational decode of LUI drives alu_op to 0x0A."""
    dut.instr.value = 0x123452B7  # LUI x5, 0x12345
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    assert observed == 0x0A, (
        f"Expected alu_op 0x0A for instr 0x123452B7, got 0x{observed:02X}"
    )
