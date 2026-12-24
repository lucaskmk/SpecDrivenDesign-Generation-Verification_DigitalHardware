import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_jal_forward_offset_redirects_fetch_address(dut):
    """A direct forward JAL moves the fetch address to PC + J when it completes."""
    reset_pc = 0x00000000
    target_pc = 0x00000014

    # The jump sits at the reset PC; four filler words place the label at +0x14.
    program = assemble_rv32i(
        """
        jal x0, target
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        target: jal x0, target
        """
    )

    # Initialize every input and apply the asynchronous reset.
    dut.clk.value = 0
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = program[reset_pc]
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release reset with the clock low, so no instruction completes yet.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == reset_pc, (
        f"instr_addr before the jump completes: expected 0x{reset_pc:08X}, "
        f"observed 0x{observed_pc:08X}"
    )
    assert dut.data_write.value == 0, (
        f"data_write while JAL is presented: expected 0, "
        f"observed {dut.data_write.value}"
    )

    # Complete exactly one instruction: the direct jump.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == target_pc, (
        f"instr_addr after JAL at PC 0x{reset_pc:08X}: expected 0x{target_pc:08X}, "
        f"observed 0x{observed_pc:08X}"
    )

    dut.clk.value = 0
    await Timer(1, unit="ns")
