import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_rs1_field_extraction(dut):
    program = assemble_rv32i("addi x1, x5, 42")
    instr_word = program[0]
    dut.instr.value = instr_word
    await Timer(1, unit="ns")
    assert int(dut.rs1.value) == 5, f"Expected rs1=5, got {int(dut.rs1.value)}"
