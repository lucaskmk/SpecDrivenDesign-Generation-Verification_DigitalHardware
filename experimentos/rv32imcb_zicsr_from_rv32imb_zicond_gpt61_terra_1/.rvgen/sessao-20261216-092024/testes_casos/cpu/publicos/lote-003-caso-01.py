import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_store_zero_base_positive_offset(dut):
    program = assemble_rv32imcb_zicond_zicsr(
        """
        sw x0, 36(x0)
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    dut.instr_data.value = program[int(dut.instr_addr.value)]
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_write = int(dut.data_write.value)
    assert observed_write == 1, (
        f"Expected data_write 1, observed {observed_write}"
    )
    observed_addr = int(dut.data_addr.value)
    assert observed_addr == 0x00000024, (
        f"Expected data_addr 0x00000024, observed 0x{observed_addr:08X}"
    )
