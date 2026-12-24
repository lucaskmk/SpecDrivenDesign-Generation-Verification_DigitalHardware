import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def direct_jump_target_is_pc_plus_imm(dut):
    """A direct unconditional jump drives target with pc + imm."""
    pc = 0x00001000
    imm = 0x00000040

    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = pc
    dut.imm.value = imm
    dut.rs1_val.value = 0x00002000
    dut.rs2_val.value = 0x00003000
    dut.is_compressed.value = 0

    await Timer(1, unit="ns")

    expected = (pc + imm) & 0xFFFFFFFF
    observed = int(dut.target.value)
    assert observed == expected, (
        f"target: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
