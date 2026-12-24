import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


WIDTH_BYTE = 0x0
WIDTH_WORD = 0x2


@cocotb.test()
async def test_store_size_selects_data_width(dut):
    """The current store's access size selects data_width without a clock edge."""
    # Each program is a single instruction located at the reset PC.
    idle_program = assemble_rv32i("addi x0, x0, 0")
    word_store_program = assemble_rv32i("sw x0, 0(x0)")
    byte_store_program = assemble_rv32i("sb x0, 0(x0)")

    # Drive every input to a known value; clk stays low for the whole test.
    dut.clk.value = 0
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = idle_program[0]
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release the asynchronous reset with no clock edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present the word store at the current PC.
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = word_store_program[pc]
    await Timer(1, unit="ns")

    observed = dut.data_width.value
    assert observed == WIDTH_WORD, (
        f"data_width for 'sw x0, 0(x0)' at PC 0x{pc:08X}: "
        f"expected 0x{WIDTH_WORD:X}, observed {observed}"
    )

    # Change only the access size; clk is still low, so no edge occurs.
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = byte_store_program[pc]
    await Timer(1, unit="ns")

    observed = dut.data_width.value
    assert observed == WIDTH_BYTE, (
        f"data_width for 'sb x0, 0(x0)' at PC 0x{pc:08X}, without a clock edge: "
        f"expected 0x{WIDTH_BYTE:X}, observed {observed}"
    )
