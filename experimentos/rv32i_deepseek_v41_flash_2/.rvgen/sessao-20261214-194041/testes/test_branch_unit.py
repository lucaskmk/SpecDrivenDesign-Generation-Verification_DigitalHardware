import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_equal_operands_taken(dut):
    """is_branch='1' with funct3="000" and rs1_data == rs2_data must give taken='1'."""
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.funct3.value = 0x0  # "000": equality
    dut.is_branch.value = 1
    await Timer(1, unit="ns")
    assert int(dut.taken.value) == 1, f"expected taken=1 for equal operands, got {int(dut.taken.value)}"
