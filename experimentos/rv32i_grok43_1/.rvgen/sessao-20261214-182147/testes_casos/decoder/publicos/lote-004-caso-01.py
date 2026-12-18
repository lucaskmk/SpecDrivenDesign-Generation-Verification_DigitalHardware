import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_rs2_field_extraction(dut):
    program = assemble_rv32i("add x3, x1, x2\n")
    instr_word = program[0]
    dut.instr.value = instr_word
    await Timer(1, unit="ns")
    assert int(dut.rs2.value) == 0x2
