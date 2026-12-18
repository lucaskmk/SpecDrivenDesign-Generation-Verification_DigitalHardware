import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_immgen_undefined_type(dut):
    program = assemble_rv32i('addi x1, x0, 42\n')
    instr_word = program[0]
    dut.instr.value = instr_word
    dut.imm_type.value = 0b101
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0x00000000
