import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def reset_release_holds_reset_pc_until_first_post_release_edge(dut):
    # Legal non-branch RV32I instruction at the reset PC. It is only ROM
    # content for the first post-reset commit; no register or data-memory
    # observation is made.
    program = assemble_rv32i("addi x1, x0, 1")
    reset_pc = 0x00000000
    first_word = int(program[reset_pc]) & 0xFFFFFFFF
    expected_next_pc = (reset_pc + 4) & 0xFFFFFFFF

    # Drive every input to a known value before any observation. The single
    # clock is started after reset is asserted.
    dut.rst.value = 1
    dut.instr_data.value = first_word
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across at least one rising edge, then release it mid-cycle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Before the first post-release clock commit, the public PC port must
    # still expose the reset PC while the same instruction remains visible.
    dut.instr_data.value = first_word
    await Timer(1, unit="ns")
    observed_before = int(dut.instr_addr.value)
    assert observed_before == reset_pc, (
        f"expected instr_addr=0x{reset_pc:08X} before first post-release clock commit, "
        f"observed 0x{observed_before:08X}"
    )

    # The first post-release rising edge commits the instruction fetched from
    # PC 0 and selects the sequential next-PC path.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed_after = int(dut.instr_addr.value)
    assert observed_after == expected_next_pc, (
        f"expected instr_addr=0x{expected_next_pc:08X} after first post-release clock commit, "
        f"observed 0x{observed_after:08X}"
    )
