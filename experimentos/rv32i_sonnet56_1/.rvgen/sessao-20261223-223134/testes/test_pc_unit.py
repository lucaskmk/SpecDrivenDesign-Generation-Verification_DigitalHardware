import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_reset_forces_pc_to_zero(dut):
    """Asynchronous reset drives pc to zero without any clock edge."""
    dut.clk.value = 0
    dut.rst.value = 0
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.imm.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")

    assert dut.pc.value == 0x00000000, (
        f"pc during reset: expected 0x00000000, observed {dut.pc.value}"
    )
