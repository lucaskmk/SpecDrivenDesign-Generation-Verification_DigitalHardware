import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_unit_async_reset(dut):
    """Verify asynchronous active-high reset forces pc to 0x00000000."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.rs1_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed_pc = int(dut.pc.value)
    assert observed_pc == 0x00000000, (
        f"Expected pc=0x00000000 during asynchronous reset, observed pc=0x{observed_pc:08X}"
    )
