import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def add_uses_second_source(dut):
    # Assemble a legal ADD with distinct, nonzero source registers.
    program = assemble_rv32imb_zicond("add x7, x5, x9")
    instr = program[0] & 0xFFFFFFFF

    dut.instr.value = instr
    dut.valid.value = 1
    await Timer(1, unit="ns")

    rs1 = (instr >> 15) & 0x1F
    rs2 = (instr >> 20) & 0x1F
    rd = (instr >> 7) & 0x1F

    imm_i_bits = (instr >> 20) & 0xFFF
    imm_i = (imm_i_bits | (0xFFFFF000 if imm_i_bits & 0x800 else 0)) & 0xFFFFFFFF

    imm_s_bits = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_s = (imm_s_bits | (0xFFFFF000 if imm_s_bits & 0x800 else 0)) & 0xFFFFFFFF

    expected = (
        rs1,
        rs2,
        rd,
        imm_i,
        imm_s,
        1,
        1,
        0,
    )
    observed = (
        int(dut.rs1_addr.value),
        int(dut.rs2_addr.value),
        int(dut.rd_addr.value),
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.uses_x_rs1.value),
        int(dut.uses_x_rs2.value),
        int(dut.is_load.value),
    )

    assert observed == expected, (
        "Expected legal ADD decode "
        f"(rs1=0x{rs1:02X}, rs2=0x{rs2:02X}, rd=0x{rd:02X}, "
        f"imm_i=0x{imm_i:08X}, imm_s=0x{imm_s:08X}, "
        f"uses_x_rs1=0x1, uses_x_rs2=0x1, is_load=0x0); "
        f"observed {tuple(f'0x{value:X}' for value in observed)}"
    )
