import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_smoke(dut):
    """Smoke test: verify SUB decoding drives alu_op to 0x1."""
    dut.opcode.value = 0x33
    dut.funct3.value = 0x0
    dut.funct7.value = 0x20
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    assert observed == 0x1, f"Expected alu_op 0x1 for SUB, got 0x{observed:x}"
