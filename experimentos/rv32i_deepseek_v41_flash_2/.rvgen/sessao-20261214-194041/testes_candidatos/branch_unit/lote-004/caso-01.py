import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_signed_less_than_negative_vs_zero(dut):
    """funct3="100" (signed less-than) with rs1_data negative and rs2_data zero must give taken='1'."""
    dut.rs1_data.value = 0x80000000  # most-negative signed value
    dut.rs2_data.value = 0x00000000
    dut.funct3.value = 0x4  # "100": signed less-than
    dut.is_branch.value = 1
    await Timer(1, unit="ns")
    observed = int(dut.taken.value)
    assert observed == 1, (
        f"expected taken=1 for signed less-than with "
        f"rs1_data=0x80000000, rs2_data=0x00000000, got {observed}"
    )
