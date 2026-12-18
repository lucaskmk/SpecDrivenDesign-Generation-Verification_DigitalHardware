import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_pc_zero(dut):
    """Asynchronous reset forces pc to 0x00000000 immediately."""
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_b.value = 0xDEADBEEF
    dut.imm_j.value = 0x12345678
    dut.imm_i.value = 0x55555555
    dut.rs1.value = 0x0F0F0F0F
    dut.branch_taken.value = 0
    dut.jump.value = 0

    # Allow simulation time for the asynchronous reset to propagate.
    await Timer(1, unit="ns")

    # Verify the reset-to-output relation: rst='1' => pc=0x00000000.
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during reset, got {int(dut.pc.value):#010x}"
    )
