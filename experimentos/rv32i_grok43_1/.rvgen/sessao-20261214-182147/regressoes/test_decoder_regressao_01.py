import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_beq_alu_op_sub(dut):
    instr = 0x00A58063  # beq x11, x10, +0
    dut.instr.value = instr
    await Timer(1, units="ns")
    assert int(dut.alu_op.value) == 0b0001, f"Expected alu_op=0x1 (SUB) for BEQ, got 0x{int(dut.alu_op.value):x}"

@cocotb.test()
async def test_bne_alu_op_sub(dut):
    instr = 0x00A59063  # bne x11, x10, +0
    dut.instr.value = instr
    await Timer(1, units="ns")
    assert int(dut.alu_op.value) == 0b0001, f"Expected alu_op=0x1 (SUB) for BNE, got 0x{int(dut.alu_op.value):x}"

@cocotb.test()
async def test_blt_alu_op_sub(dut):
    instr = 0x00A5C063  # blt x11, x10, +0
    dut.instr.value = instr
    await Timer(1, units="ns")
    assert int(dut.alu_op.value) == 0b0001, f"Expected alu_op=0x1 (SUB) for BLT, got 0x{int(dut.alu_op.value):x}"

@cocotb.test()
async def test_bltu_alu_op_sub(dut):
    instr = 0x00A5E063  # bltu x11, x10, +0
    dut.instr.value = instr
    await Timer(1, units="ns")
    assert int(dut.alu_op.value) == 0b0001, f"Expected alu_op=0x1 (SUB) for BLTU, got 0x{int(dut.alu_op.value):x}"
