import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_funct3_field_extraction(dut):
    program = assemble_rv32i('slti x1, x0, 5')
    instr_word = program[0]
    dut.instr.value = instr_word
    await Timer(1, unit="ns")
    assert int(dut.funct3.value) == 0x2
