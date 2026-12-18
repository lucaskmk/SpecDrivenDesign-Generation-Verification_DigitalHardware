import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_ctrl_smoke(dut):
    # Drive ADD instruction: opcode=0110011, funct3=000, funct7=0000000, rd=1, rs1=2, rs2=3
    dut.instr.value = 0x001100B3
    dut.cmp_lt_s.value = 0
    dut.cmp_lt_u.value = 0
    await Timer(1, unit="ns")
    assert dut.reg_write.value == 1, f"Expected reg_write=1 for ADD, got {dut.reg_write.value}"
