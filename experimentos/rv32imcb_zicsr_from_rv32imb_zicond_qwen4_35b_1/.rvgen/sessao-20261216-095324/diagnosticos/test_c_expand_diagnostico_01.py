import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_expand_diagnostico_01(dut):
    # C.ADDI x8, x8, 0  ->  ci = 0x0401
    #   ci(1:0)="01"  -> quadrant 1, is_compr='1'
    #   ci(15:13)="000" -> C.ADDI, rd=rs1=ci(11:7)=01000=x8, imm=0
    # Canonical I-type expansion: addi x8, x8, 0 = 0x00040413
    #   imm[11:0]=0x000, rs1=01000, funct3=000, rd=01000, opcode=0010011
    dut.instr_fetch.value = 0x00000401
    await Timer(1, unit="ns")

    obs_compr = int(dut.is_compr.value)
    obs_illegal = int(dut.illegal.value)
    obs_instr32 = int(dut.instr32.value)

    assert obs_compr == 1 and obs_illegal == 0 and obs_instr32 == 0x00040413, \
        f"Expected (is_compr=1, illegal=0, instr32=0x00040413), " \
        f"observed (is_compr={obs_compr}, illegal={obs_illegal}, " \
        f"instr32=0x{obs_instr32:08X})"
