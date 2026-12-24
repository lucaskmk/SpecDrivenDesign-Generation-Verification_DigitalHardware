import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def op_imm_srai_selects_sra_alu_op(dut):
    """OP-IMM with funct3=0x5 and funct7=0x20 (SRAI) must give alu_op=0xD."""
    # Decoded fields of the legal instruction: srai x5, x6, 4
    # The shift amount occupies instr[24:20], which is not an input of this entity.
    opcode = 0x13
    funct3 = 0x5
    funct7 = 0x20

    # Contract alu_op code for SRA. SRL is 0x5 and ADD is 0x0.
    expected = 0xD

    dut.opcode.value = opcode
    dut.funct3.value = funct3
    dut.funct7.value = funct7
    await Timer(1, unit="ns")

    observed = dut.alu_op.value
    assert observed == expected, (
        f"SRAI opcode=0x{opcode:02X} funct3=0x{funct3:X} funct7=0x{funct7:02X}: "
        f"alu_op expected 0x{expected:X} (SRA), observed {observed}"
    )
