import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


async def _fetch_instruction(dut, program):
    """Drive instr_data asynchronously for the current instr_addr and settle."""
    pc = int(dut.instr_addr.value)
    assert pc in program, (
        f"Expected instr_addr in program map, got 0x{pc:08X}"
    )
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")
    return pc


@cocotb.test()
async def test_jal_pc_relative_target_redirection(dut):
    """Verify JAL redirects instr_addr to pc + J instead of pc + 4 with data_write=0."""
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "jal x0, target\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "target: addi x0, x0, 0"
    )

    jal_pc = 0x00000008
    sequential_pc = 0x0000000C
    target_pc = 0x00000018

    # Drive all inputs to known values, assert asynchronous reset, and start clock.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Execute the short sequential no-op prefix to establish a non-zero PC before JAL.
    for expected_prefix_pc in (0x00000000, 0x00000004):
        observed_pc = await _fetch_instruction(dut, program)
        assert observed_pc == expected_prefix_pc, (
            f"Expected prefix instr_addr=0x{expected_prefix_pc:08X}, "
            f"got 0x{observed_pc:08X}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Present JAL at the non-zero PC and confirm data_write stays deasserted.
    observed_jal_pc = await _fetch_instruction(dut, program)
    assert observed_jal_pc == jal_pc, (
        f"Expected JAL instr_addr=0x{jal_pc:08X}, got 0x{observed_jal_pc:08X}"
    )
    observed_dw_jal = int(dut.data_write.value)
    assert observed_dw_jal == 0, (
        f"Expected data_write=0 during JAL at 0x{jal_pc:08X}, "
        f"got {observed_dw_jal}"
    )

    # Commit JAL and verify instr_addr redirects to pc + J rather than pc + 4.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed_target_pc = int(dut.instr_addr.value)
    assert observed_target_pc != sequential_pc, (
        f"Expected JAL at 0x{jal_pc:08X} to redirect to 0x{target_pc:08X}, "
        f"not sequential 0x{observed_target_pc:08X}"
    )
    assert observed_target_pc == target_pc, (
        f"Expected JAL target instr_addr=0x{target_pc:08X}, "
        f"got 0x{observed_target_pc:08X}"
    )

    # Present the no-op at the target address and verify data_write remains deasserted.
    await _fetch_instruction(dut, program)
    observed_dw_target = int(dut.data_write.value)
    assert observed_dw_target == 0, (
        f"Expected data_write=0 at target 0x{target_pc:08X}, "
        f"got {observed_dw_target}"
    )
