import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_smoke(dut):
    """Smoke test: verify LUI decodes to ALU_PASS_B on alu_op."""
    dut.instr.value = 0x123452B7
    await Timer(1, unit="ns")
    observed = int(dut.alu_op.value)
    assert observed == 0x0A, f"Expected alu_op=0x0A for LUI (0x123452B7), got 0x{observed:02X}"
