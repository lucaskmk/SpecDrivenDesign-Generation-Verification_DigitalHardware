import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_lw_request_after_reset_release(dut):
    """A LW fetched right after reset release presents a load request on the
    public data bus: data_write = 0, data_addr = I immediate, data_width = word.
    No clock edge is generated."""
    # Legal assembly: LW with base x0, rd x0 and a small word-aligned immediate.
    program = assemble_rv32i(
        "lw x0, 0x24(x0)\n"
        "halt: jal x0, halt\n"
    )

    expected_addr = 0x00000024

    # Drive every input to a known value; the clock is held constant.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Reset forces PC to 0; serve the instruction at the current instr_addr.
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{pc:08X}"
    )
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")

    # Release reset away from any clock edge (clk stays constant at 0).
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # Serve the single instruction word at the current instr_addr.
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"instr_addr after release: expected 0x00000000, observed 0x{pc:08X}"
    )
    dut.instr_data.value = program[pc]
    await Timer(2, unit="ns")

    # Public observations of the load request, with no clock edge.
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"instr_addr before any edge: expected 0x00000000, observed 0x{pc:08X}"
    )

    write = int(dut.data_write.value)
    assert write == 0, (
        f"data_write for LW: expected 0, observed {write}"
    )

    addr = int(dut.data_addr.value)
    assert addr == expected_addr, (
        f"data_addr for LW x0, 0x24(x0): expected 0x{expected_addr:08X}, "
        f"observed 0x{addr:08X}"
    )

    width = int(dut.data_width.value)
    assert width == 0x2, (
        f"data_width for LW: expected 0x2, observed 0x{width:X}"
    )

    # Still no edge: the PC must remain unchanged.
    await Timer(2, unit="ns")
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"instr_addr after settling: expected 0x00000000, observed 0x{pc:08X}"
    )
