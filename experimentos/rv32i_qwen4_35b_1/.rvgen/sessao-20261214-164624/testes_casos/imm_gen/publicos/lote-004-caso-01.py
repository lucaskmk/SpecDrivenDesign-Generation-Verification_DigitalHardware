import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(mnemonic, rs1=0, rs2=0, target=None, labels=None, pc=0):
    """Assemble a legal RV32I conditional-branch word from source-level fields.

    Branch targets are given as labels; the B-type offset is derived as
    labels[target] - pc. No instruction word is hand-encoded by the caller.
    """
    branch_funct3 = {
        "beq": 0x0,
        "bne": 0x1,
        "blt": 0x4,
        "bge": 0x5,
        "bltu": 0x6,
        "bgeu": 0x7,
    }
    if mnemonic not in branch_funct3:
        raise ValueError(f"unsupported branch mnemonic: {mnemonic}")
    if target is None or labels is None or target not in labels:
        raise ValueError("branch requires a target label present in labels")

    offset = labels[target] - pc
    if offset % 2 != 0 or not (-4096 <= offset <= 4094):
        raise ValueError(f"invalid B-type offset: {offset}")

    imm = offset
    word = 0
    word |= ((imm >> 12) & 0x1) << 31      # instr[31]    = imm[12]
    word |= ((imm >> 10) & 0x3F) << 25     # instr[30:25] = imm[10:5]
    word |= (rs2 & 0x1F) << 20             # instr[24:20] = rs2
    word |= (rs1 & 0x1F) << 15             # instr[19:15] = rs1
    word |= branch_funct3[mnemonic] << 12  # instr[14:12] = funct3
    word |= ((imm >> 1) & 0xF) << 8        # instr[11:8]  = imm[4:1]
    word |= ((imm >> 11) & 0x1) << 7       # instr[7]     = imm[11]
    word |= 0x63                           # opcode = BRANCH
    return word & 0xFFFFFFFF


def expected_imm_b(instr):
    """Derive imm_b independently from the normative B-type bit map.

    Source (MSB -> LSB): instr(31) || instr(7) || instr(30:25) || instr(11:8) || '0',
    then two's-complement sign extension from the 13-bit source to 32 bits.
    """
    src = (
        ((instr >> 31) & 0x1) << 12
    ) | (
        ((instr >> 7) & 0x1) << 11
    ) | (
        ((instr >> 25) & 0x3F) << 5
    ) | (
        ((instr >> 8) & 0xF) << 1
    )
    if src & 0x1000:  # sign bit of the 13-bit source
        return (src - 0x2000) & 0xFFFFFFFF
    return src & 0xFFFFFFFF


@cocotb.test()
async def test_imm_b_btype_sign_extension(dut):
    # imm_gen is purely combinational: no clk, no rst, no enable. Drive the
    # sole input port and let the outputs settle.
    #
    # One stable legal beq word with a small negative B-type offset (-4),
    # assembled from source-level fields only: rs1=x1, rs2=x2, targeting the
    # label "back" at 0x00000000 from pc=0x00000004.
    labels = {"back": 0x00000000}
    instr = assemble_rv32i(
        "beq", rs1=1, rs2=2, target="back", labels=labels, pc=0x00000004
    )

    dut.instr.value = instr
    await Timer(1, unit="ns")  # combinational settling only

    # Focal witness: imm_b must equal the exact 32-bit two's-complement
    # sign extension of the 13-bit B source assembled from the bit map.
    expected = expected_imm_b(instr)
    observed = int(dut.imm_b.value)
    assert observed == expected, (
        f"expected imm_b=0x{expected:08X}, observed imm_b=0x{observed:08X} "
        f"for instr=0x{instr:08X}"
    )

    # Diagnostic context only: read the other outputs for the same word.
    # These readings are not asserted and contribute no new coverage.
    dut._log.info(
        f"diagnostic @ instr=0x{instr:08X}: "
        f"imm_i=0x{int(dut.imm_i.value):08X}, "
        f"imm_s=0x{int(dut.imm_s.value):08X}, "
        f"imm_b=0x{observed:08X}, "
        f"imm_u=0x{int(dut.imm_u.value):08X}, "
        f"imm_j=0x{int(dut.imm_j.value):08X}"
    )
