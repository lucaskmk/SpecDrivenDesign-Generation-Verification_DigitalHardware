import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_pc_zero(dut):
    # Drive every input port to a known, defined level.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_j.value = 0x00000000
    dut.imm_i.value = 0x00000000
    dut.imm_b.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.branch_taken.value = 0
    dut.jal.value = 0
    dut.jalr.value = 0

    # Reset is asynchronous and active-high: pc must read 0x00000000
    # immediately, without waiting for any rising edge of clk.
    await Timer(1, unit="ns")

    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during reset, observed {int(dut.pc.value):#010x}"
    )
