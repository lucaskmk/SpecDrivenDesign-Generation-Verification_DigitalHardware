import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_immgen_s_immediate(dut):
    prog1 = assemble_rv32i('sw x2, -2048(x1)\n')
    instr1 = list(prog1.values())[0]
    dut.instr.value = instr1
    dut.imm_type.value = 0b001
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0xFFFFF800

    prog2 = assemble_rv32i('sw x3, -1024(x4)\n')
    instr2 = list(prog2.values())[0]
    dut.instr.value = instr2
    dut.imm_type.value = 0b001
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0xFFFFFC00

    prog3 = assemble_rv32i('sw x5, -4(x6)\n')
    instr3 = list(prog3.values())[0]
    dut.instr.value = instr3
    dut.imm_type.value = 0b001
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0xFFFFFFFC
