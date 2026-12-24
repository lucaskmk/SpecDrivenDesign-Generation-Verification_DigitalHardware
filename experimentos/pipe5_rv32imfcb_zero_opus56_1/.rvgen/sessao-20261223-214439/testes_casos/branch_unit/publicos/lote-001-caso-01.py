import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_jal_pc_relative_target(dut):
    """With is_jalr deasserted, target is pc + imm (witnessed by a valid JAL)."""
    pc = 0x00001000
    imm = 0x00000234
    rs1_data = 0x00020001
    rs2_data = 0x00400000

    # Drive every input: the DUT is combinational, so this fully initializes it.
    dut.valid.value = 1
    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.is_compressed.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = pc
    dut.imm.value = imm
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data

    await Timer(1, unit="ns")

    # pc + imm; an rs1_data base would give 0x00020235 (0x00020234 with bit 0
    # cleared) and an rs2_data base would give 0x00400234.
    expected = 0x00001234
    observed = int(dut.target.value)
    assert observed == expected, (
        f"JAL target (pc + imm): expected 0x{expected:08X}, "
        f"observed 0x{observed:08X} with pc=0x{pc:08X}, imm=0x{imm:08X}, "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}"
    )
