import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_aligned_sw_word_width(dut):
    program = assemble_rv32imcb_zicond_zicsr("""
        sw x0, 0(x0)
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"Expected reset PC 0x00000000, observed 0x{pc:08X}"
    )

    dut.instr_data.value = program[pc]
    dut.rst.value = 0
    await Timer(1, unit="ns")

    write = int(dut.data_write.value)
    assert write == 1, f"Expected data_write 1 for SW, observed {write}"

    width = int(dut.data_width.value)
    assert width == 0x2, (
        f"Expected word data_width 0x2, observed 0x{width:X}"
    )
