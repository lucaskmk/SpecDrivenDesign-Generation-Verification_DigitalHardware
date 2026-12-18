import cocotb
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_pc_advances_by_4_after_reset(dut):
    prog = assemble_rv32i('addi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0')
    nop_word = prog[0]

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = nop_word
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000

    dut.clk.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000004
