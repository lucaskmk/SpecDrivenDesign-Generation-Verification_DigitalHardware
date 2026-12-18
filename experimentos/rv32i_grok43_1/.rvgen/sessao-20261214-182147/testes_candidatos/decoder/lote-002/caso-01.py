import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_rd_field_extraction(dut):
    program = assemble_rv32i('addi x5, x0, 1')
    instr_word = program[0]
    dut.instr.value = instr_word
    await Timer(1, unit="ns")
    assert int(dut.rd.value) == 0x5, f"Expected rd=0x5, got {hex(int(dut.rd.value))}"
