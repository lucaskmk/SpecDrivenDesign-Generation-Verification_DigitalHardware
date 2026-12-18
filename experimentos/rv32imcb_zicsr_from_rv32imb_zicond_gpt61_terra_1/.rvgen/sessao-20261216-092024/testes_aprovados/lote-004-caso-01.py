import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_byte_store_width(dut):
    program = assemble_rv32imcb_zicond_zicsr("""
        sb x0, 0(x0)
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    dut.instr_data.value = program[int(dut.instr_addr.value)]
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_write = int(dut.data_write.value)
    assert observed_write == 1, (
        f"Expected data_write 1 for byte store, observed {observed_write}"
    )

    observed_width = int(dut.data_width.value)
    assert observed_width == 0x0, (
        f"Expected byte data_width 0x0, observed 0x{observed_width:X}"
    )
