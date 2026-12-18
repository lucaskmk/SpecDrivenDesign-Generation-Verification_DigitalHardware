import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_sw_presents_store_request_after_reset_release(dut):
    """A single SW (x0 base, x0 data, offset 0x14) fetched right after reset
    release drives the data-side store request combinationally, with no clock edge."""
    store_offset = 0x00000014  # word-aligned, small, non-zero S immediate

    program = assemble_rv32i("sw x0, 20(x0)")
    assert 0x00000000 in program, "assembler output must contain the word at pc 0x00000000"
    store_word = program[0x00000000] & 0xFFFFFFFF

    # Drive every input to a known value; clk is held constant (no edge is generated).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Assert asynchronous reset (no data_write check while rst = 1).
    dut.rst.value = 1
    await Timer(1, unit="ns")
    pc_in_reset = int(dut.instr_addr.value)
    assert pc_in_reset == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{pc_in_reset:08X}"
    )

    # Release reset away from any clock edge (clk stays low).
    dut.rst.value = 0
    await Timer(1, unit="ns")
    pc_after_release = int(dut.instr_addr.value)
    assert pc_after_release == 0x00000000, (
        f"instr_addr after reset release: expected 0x00000000, "
        f"observed 0x{pc_after_release:08X}"
    )

    # Present the store instruction fetched at the current PC.
    dut.instr_data.value = program[pc_after_release] & 0xFFFFFFFF
    await Timer(2, unit="ns")

    # Sample the data-side outputs in the store cycle, before any rising edge.
    observed_write = int(dut.data_write.value)
    observed_width = int(dut.data_width.value)
    observed_addr = int(dut.data_addr.value)
    observed_data = int(dut.data_write_data.value)
    observed_pc = int(dut.instr_addr.value)

    assert observed_write == 1, (
        f"data_write in SW cycle: expected 1, observed {observed_write}"
    )
    assert observed_width == 0x2, (
        f"data_width in SW cycle: expected 0x2, observed 0x{observed_width:X}"
    )
    assert observed_addr == store_offset, (
        f"data_addr in SW cycle: expected 0x{store_offset:08X}, "
        f"observed 0x{observed_addr:08X}"
    )
    assert observed_data == 0x00000000, (
        f"data_write_data in SW cycle: expected 0x00000000, "
        f"observed 0x{observed_data:08X}"
    )
    assert observed_pc == 0x00000000, (
        f"instr_addr before the edge: expected 0x00000000, observed 0x{observed_pc:08X}"
    )
