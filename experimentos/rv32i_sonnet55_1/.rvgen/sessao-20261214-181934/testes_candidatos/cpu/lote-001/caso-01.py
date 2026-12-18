import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_sequential_pc_plus4_after_one_cycle(dut):
    """One completed NOP-class cycle moves instr_addr from 0x00000000 to 0x00000004."""
    # NOP-class ALU immediate word, assembled from source.
    program = assemble_rv32i("addi x0, x0, 0")
    nop_word = program[0x00000000]

    # Drive every input to a known value before the first observation.
    # The instruction input answers every fetch with the same NOP-class word.
    dut.rst.value = 1
    dut.instr_data.value = nop_word
    dut.data_read_data.value = 0x00000000
    dut.clk.value = 0

    # Single shared clock for the DUT (10 ns period).
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Reset is asserted: the PC must be 0x00000000 (support only, no data_write check).
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{observed:08X}"
    )

    # Release reset away from a rising clock edge: 2 ns after a falling edge.
    await FallingEdge(dut.clk)
    await Timer(2, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Before the first completed cycle the PC is still 0x00000000.
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"instr_addr after reset release, before first edge: "
        f"expected 0x00000000, observed 0x{observed:08X}"
    )
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"data_write in sampled NOP cycle: expected 0, observed {observed_write}"
    )

    # Exactly one instruction cycle completes at the next rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"instr_addr after one completed cycle: expected 0x00000004, "
        f"observed 0x{observed:08X}"
    )
