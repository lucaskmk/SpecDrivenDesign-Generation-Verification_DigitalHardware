"""Standalone Cocotb test for entity `ctrl` (pure combinational decoder).

Focal causal behavior -- single new case
----------------------------------------
A legal store-class instruction word in the byte-width row of the SB/SH/SW
family (SB: opcode 0100011 with funct3 000) asserts the byte access-width
code 0x0 ("00") on the public port `mem_width`, in the same settled
combination as the rest of the store-class defaults, with zero latency and
with no dependence on the operand ports or on any prior stimulus.

Coverage claim
--------------
Only `mem_width` taking the byte-width code for a legal byte-row store word
is claimed as newly covered by this case.  The remaining store-class
defaults (`reg_write`, `wb_sel`, `alu_src`, `imm_sel`, `pc_src`,
`branch_taken`, `mem_write`, `load_sel`) are co-observed in the same
settled tuple because the harness convention compares the full
nine-element tuple; they are NOT claimed as newly covered here.

Explicitly not introduced: a width sweep across the SB/SH/SW rows, a second
control class, operand variation, a register-field pair, a word pair, or
any stimulus not expressible by the legal assembler below.
"""

import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# Legal-source assembler for the RV32IMB_Zicond profile.
#
# Every instruction word used by this module is produced by this assembler
# from explicit instruction fields; no nonzero instruction word is
# hand-encoded as a hex literal anywhere in this file.  Field placement
# follows the normative construction formula of the ctrl contract:
#
#   (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12)
#   | (rd << 7) | opcode
#
# For the S-type store family the immediate is split: imm[4:0] occupies
# bits [11:7] and imm[11:5] occupies bits [31:25], so the `rd` parameter is
# not consumed by store mnemonics.
# ---------------------------------------------------------------------------

STORE_OPCODE = 0x23  # opcode 0100011

# Within opcode 0100011, funct3 alone selects the store width row:
# 000 = SB (byte), 001 = SH (halfword), 010 = SW (word).
STORE_FUNCT3 = {
    "sb": 0x0,
    "sh": 0x1,
    "sw": 0x2,
}


def assemble_rv32imb_zicond(mnemonic, rd=0, rs1=0, rs2=0, imm=0):
    """Return the 32-bit word of one legal RV32IMB_Zicond instruction.

    The word is built field by field from the normative construction
    formula; `rd` is unused for the S-type store family because bits
    [11:7] carry imm[4:0] there.
    """
    if mnemonic not in STORE_FUNCT3:
        raise ValueError("mnemonic not supported by this assembler: " + str(mnemonic))
    funct3 = STORE_FUNCT3[mnemonic]
    imm_field = imm & 0xFFF
    word = 0x0
    word |= ((imm_field >> 5) & 0x7F) << 25   # imm[11:5] -> bits [31:25]
    word |= (rs2 & 0x1F) << 20                # rs2       -> bits [24:20]
    word |= (rs1 & 0x1F) << 15                # rs1       -> bits [19:15]
    word |= (funct3 & 0x7) << 12              # funct3    -> bits [14:12]
    word |= (imm_field & 0x1F) << 7           # imm[4:0]  -> bits [11:7]
    word |= STORE_OPCODE                      # opcode    -> bits [6:0]
    return word & 0xFFFFFFFF


def _fmt_tuple(values):
    """Format a sampled/expected tuple as a list of hexadecimal codes."""
    return "(" + ", ".join("0x{:X}".format(v) for v in values) + ")"


@cocotb.test()
async def test_store_byte_row_mem_width(dut):
    """A legal byte-row store word (SB) drives mem_width to the byte code 0x0.

    Stimulus: one legal store-class instruction word selecting the
    byte-width row of the SB/SH/SW family, assembled from fields with the
    base register x2, the stored register x3 and offset #0 -- the same
    fixed field values used by the existing store-class witness.  Both
    operand ports are held at one fixed non-comparing pair
    (rs1_data = 0xFFFFFFFF, rs2_data = 0x00000001).

    ctrl is purely combinational and memoryless: it declares no reset port
    and holds no state, so independent initialization means driving every
    declared input port to a known value before the first sample.
    """
    # --- stimulus: legal byte-row store word, built from fields -----------
    instr = assemble_rv32imb_zicond("sb", rs1=2, rs2=3, imm=0)

    # Mechanical field verification of the stimulus word: opcode 0100011
    # with funct3 000 is the SB byte-width row, never the SW word row.
    assert (instr & 0x7F) == 0x23, (
        "store stimulus opcode: expected 0x23 (0100011), observed 0x{:X}".format(instr & 0x7F)
    )
    assert ((instr >> 12) & 0x7) == 0x0, (
        "store stimulus funct3: expected 0x0 (byte-width row), observed 0x{:X}".format(
            (instr >> 12) & 0x7
        )
    )

    # --- fixed non-comparing operand pair ---------------------------------
    rs1_data = 0xFFFFFFFF
    rs2_data = 0x00000001

    # Drive every declared input port to a known value.
    dut.instr.value = instr
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data

    # Purely combinational DUT: let the delta cycles settle (zero latency).
    await Timer(1, unit="ps")

    # --- focal observation: mem_width takes the byte-width code -----------
    observed_width = int(dut.mem_width.value)
    assert observed_width == 0x0, (
        "mem_width for the legal byte-row store word 0x{:08X}: "
        "expected 0x0 (\"00\", byte access width), observed 0x{:X}".format(instr, observed_width)
    )

    # --- harness convention: full nine-element settled tuple --------------
    # reg_write, wb_sel, alu_src, imm_sel, pc_src, branch_taken, mem_write,
    # mem_width, load_sel.  Only mem_width is claimed as new coverage.
    observed = (
        int(dut.reg_write.value),
        int(dut.wb_sel.value),
        int(dut.alu_src.value),
        int(dut.imm_sel.value),
        int(dut.pc_src.value),
        int(dut.branch_taken.value),
        int(dut.mem_write.value),
        int(dut.mem_width.value),
        int(dut.load_sel.value),
    )
    expected = (0x0, 0x0, 0x1, 0x1, 0x0, 0x0, 0x1, 0x0, 0x0)
    assert observed == expected, (
        "store-class settled tuple for 0x{:08X}: expected {}, observed {}".format(
            instr, _fmt_tuple(expected), _fmt_tuple(observed)
        )
    )
