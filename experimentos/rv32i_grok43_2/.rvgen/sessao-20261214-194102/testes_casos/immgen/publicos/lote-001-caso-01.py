import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_immgen_sign_bit_i_type(dut):
    prog_pos = assemble_rv32i('addi x1, x0, 1\n')
    instr_pos = list(prog_pos.values())[0]
    prog_neg = assemble_rv32i('addi x1, x0, -1\n')
    instr_neg = list(prog_neg.values())[0]

    dut.instr.value = instr_pos
    dut.imm_type.value = 0b000
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0x00000001

    dut.instr.value = instr_neg
    dut.imm_type.value = 0b000
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0xFFFFFFFF
