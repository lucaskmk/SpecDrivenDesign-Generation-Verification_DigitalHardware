import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_jal_x0_forward_redirects_next_pc(dut):
    """JAL x0 with a forward offset of 12 moves the next instr_addr to pc + J, not pc + 4."""
    program = assemble_rv32i(
        "jal x0, target\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "target: addi x0, x0, 0\n"
    )
    nop_word = assemble_rv32i("addi x0, x0, 0")[0]
    jump_offset = 12
    assert program[0] != nop_word, "program word at 0x00000000 must be the JAL, not a NOP"

    def fetch(addr):
        # Every unmapped fetch address answers a NOP-class word.
        return program.get(addr, nop_word)

    async def serve_instruction():
        # Let the DUT settle, answer the current fetch address, then settle again.
        await Timer(1, unit="ns")
        addr = int(dut.instr_addr.value)
        dut.instr_data.value = fetch(addr)
        await Timer(1, unit="ns")

    # Drive every input to a known value before the first read.
    dut.rst.value = 1
    dut.clk.value = 0
    dut.instr_data.value = nop_word
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Reset is held across at least one rising edge, then released mid-cycle with clk low.
    await RisingEdge(dut.clk)
    await serve_instruction()
    reset_addr = int(dut.instr_addr.value)
    assert reset_addr == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{reset_addr:08X}"
    )
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await serve_instruction()

    # Before the edge: PC is 0 and the JAL is not a store.
    pc_before = int(dut.instr_addr.value)
    assert pc_before == 0x00000000, (
        f"instr_addr before edge: expected 0x00000000, observed 0x{pc_before:08X}"
    )
    wr_before = int(dut.data_write.value)
    assert wr_before == 0, f"data_write before edge: expected 0, observed {wr_before}"
    assert int(dut.instr_data.value) == program[0], (
        f"instr_data before edge: expected 0x{program[0]:08X}, "
        f"observed 0x{int(dut.instr_data.value):08X}"
    )

    # One completed instruction.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    expected_pc = (0x00000000 + jump_offset) & 0xFFFFFFFF
    sequential_pc = 0x00000004
    assert expected_pc != sequential_pc, "test bug: jump target must differ from pc + 4"
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == expected_pc, (
        f"instr_addr after JAL: expected 0x{expected_pc:08X}, observed 0x{observed_pc:08X}"
    )
    assert observed_pc != sequential_pc, (
        f"instr_addr after JAL must differ from pc + 4 (0x{sequential_pc:08X}), "
        f"observed 0x{observed_pc:08X}"
    )

    # The following fetch comes from the target address and is a NOP there.
    await serve_instruction()
    fetched_addr = int(dut.instr_addr.value)
    assert fetched_addr == expected_pc, (
        f"fetch address after settle: expected 0x{expected_pc:08X}, observed 0x{fetched_addr:08X}"
    )
    wr_after = int(dut.data_write.value)
    assert wr_after == 0, f"data_write at target: expected 0, observed {wr_after}"
