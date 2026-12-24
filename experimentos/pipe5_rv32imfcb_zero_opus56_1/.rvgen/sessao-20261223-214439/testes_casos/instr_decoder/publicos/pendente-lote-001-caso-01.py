import cocotb
from cocotb.triggers import Timer


ALU_OP_XOR = 5  # contract code for XOR; the default ADD code is 0

OPCODE_OP_IMM = 0x13
FUNCT3_XORI = 0x4

# Golden encoding of 'xori x5, x6, 9'
XORI_X5_X6_9 = 0x00934293


def encode_i_type(opcode, funct3, rd, rs1, imm):
    """Encode one 32-bit I-type instruction from its architectural fields."""
    word = (
        ((imm & 0xFFF) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )
    return word & 0xFFFFFFFF


@cocotb.test()
async def xori_selects_xor_alu_operation(dut):
    """XORI must select the XOR ALU operation instead of the default ADD."""
    source = "xori x5, x6, 9"
    instr = encode_i_type(OPCODE_OP_IMM, FUNCT3_XORI, rd=5, rs1=6, imm=9)

    # Validate the stimulus itself before it reaches the DUT.
    assert instr == XORI_X5_X6_9, (
        f"'{source}': expected encoding 0x{XORI_X5_X6_9:08X}, "
        f"observed 0x{instr:08X}"
    )

    # The entity is combinational: driving every input fully initializes it.
    dut.instr.value = instr
    dut.illegal_c.value = 0
    dut.frm.value = 0x0
    dut.fs.value = 0x1

    await Timer(1, unit="ns")

    context = f"'{source}' instr=0x{instr:08X} illegal_c=0 frm=0x0 fs=0x1"

    observed_illegal = int(dut.illegal.value)
    assert observed_illegal == 0, (
        f"{context}: expected illegal=0, observed illegal={observed_illegal}"
    )

    observed_alu_op = int(dut.alu_op.value)
    assert observed_alu_op == ALU_OP_XOR, (
        f"{context}: expected alu_op=0x{ALU_OP_XOR:02X} (XOR), "
        f"observed alu_op=0x{observed_alu_op:02X}"
    )
