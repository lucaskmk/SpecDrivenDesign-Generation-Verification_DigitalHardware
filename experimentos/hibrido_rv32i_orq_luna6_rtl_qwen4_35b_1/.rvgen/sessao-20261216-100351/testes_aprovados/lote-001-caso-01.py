import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def store_is_suppressed_during_reset(dut):
    program = assemble_rv32i("sw x1, 0(x0)")

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 0, f"expected data_write 0, observed {observed}"
