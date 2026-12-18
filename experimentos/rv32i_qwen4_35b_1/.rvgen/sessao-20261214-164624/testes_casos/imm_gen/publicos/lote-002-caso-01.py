import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(mnemonic, rd=None, imm=None):
    """Minimal RV32I assembler covering the instruction form needed here.

    Only ``lui`` is required by this test. ``imm`` is taken as the 20-bit
    U-type source field that occupies instruction bits [31:12]; the helper
    places it verbatim, fills the destination-register field with ``rd``, and
    ORs in the fixed LUI opcode. This produces a legal RV32I word without
    hand-encoding it.
    """
    if mnemonic != "lui":
        raise ValueError(f"assemble_rv32i: unsupported mnemonic '{mnemonic}'")
    if rd is None or imm is None:
        raise ValueError("assemble_rv32i('lui') requires both rd and imm")
    imm_field = imm & 0xFFFFF      # 20-bit U source field -> instr[31:12]
    rd_field = rd & 0x1F           # destination register  -> instr[11:7]
    opcode = 0x37                  # LUI opcode (0110111)  -> instr[6:0]
    return (imm_field << 12) | (rd_field << 7) | opcode


@cocotb.test()
async def test_imm_u_no_sign_extension(dut):
    # Focal behavior: the U-type immediate path (operation O4) applies NO
    # signed conversion, NO resize, and NO replication of instr(31). The
    # twenty source bits instr[31:12] are placed verbatim into imm_u[31:12]
    # and imm_u[11:0] are literal zeros.
    #
    # Stimulus: one stable legal LUI word whose 20-bit U source field has
    # only its most significant bit (instr[31]) set; every other used U
    # source bit (instr[30:12]) is clear, and the unused low bits are held
    # at defined values (rd=0, LUI opcode). This is the single-factor
    # selection under which a sign-extending or fully replicating
    # implementation diverges from the normative result.
    instr_word = assemble_rv32i("lui", rd=0, imm=0x80000)
    dut.instr.value = instr_word
    await Timer(1, unit="ns")  # purely combinational: allow settling

    # Expected value derived from the normative bit map (not copied from any
    # vector table): imm_u[31:12] = instr[31:12], imm_u[11:0] = '0'. Thus
    # imm_u is the instruction word with its low twelve bits forced to zero.
    expected = instr_word & 0xFFFFF000
    observed = int(dut.imm_u.value)
    assert observed == expected, (
        f"expected imm_u=0x{expected:08X}, observed imm_u=0x{observed:08X}"
    )
