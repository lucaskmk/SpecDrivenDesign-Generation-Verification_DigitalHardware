import cocotb
from cocotb.triggers import Timer


def assemble_rv32imcb_zicond_zicsr(mnemonic, *args):
    """Assemble a single RV32IMCB_Zicond_Zicsr instruction word.

    Provides legal instruction encoding for tests. Only the mnemonics
    needed by the current test are implemented. For branch instructions a
    label argument is accepted for readability; the immediate offset does
    not affect any ctrl output (ctrl emits only the B-form selector).
    """
    if mnemonic == "beq":
        rs1_str, rs2_str, _label = args
        rs1 = int(rs1_str[1:])  # "xN" -> N
        rs2 = int(rs2_str[1:])
        # B-type layout:
        #   [31:25]=imm[12|10:5], [24:20]=rs2, [19:15]=rs1,
        #   [14:12]=funct3, [11:7]=imm[4:1|11], [6:0]=opcode
        # opcode=1100011 (0x63), funct3=000; immediate bits are don't-care
        # for ctrl, so imm=0 is used.
        instr = (rs2 << 20) | (rs1 << 15) | 0x63
        return instr
    raise ValueError(f"Unsupported mnemonic: {mnemonic}")


@cocotb.test()
async def test_beq_drives_imm_sel_b_form(dut):
    """Focal: a legal BEQ instruction drives imm_sel to the B immediate form ("010").

    A single conditional-branch word (BEQ, funct3=000) built from the
    canonical anchor register fields (rs1=x1, rs2=x2) is applied with the
    suite's fixed non-comparing operand pair so the branch condition is
    false (not taken). The operand ports only establish the not-taken
    condition; they are not the focal factor. ctrl is purely combinational
    and memoryless, so no reset or prior state is required.
    """
    # Build the BEQ instruction from canonical anchor register fields using
    # the legal assembler; a symbolic label is used for the branch target.
    instr_word = assemble_rv32imcb_zicond_zicsr("beq", "x1", "x2", "branch_target")

    # Suite's fixed non-comparing operand pair: rs1_data != rs2_data makes
    # the BEQ condition false, so the branch is not taken.
    rs1_val = 0xFFFFFFFF
    rs2_val = 0x00000001

    # Drive all three inputs to known values (ctrl has no reset port).
    dut.instr.value = instr_word
    dut.rs1_data.value = rs1_val
    dut.rs2_data.value = rs2_val

    # Allow combinational settling (zero-latency contract; >= two delta cycles).
    await Timer(1, unit="ns")

    # === FOCAL OBSERVATION ===
    # imm_sel must equal the B immediate form "010" for a conditional branch.
    imm_sel_val = int(dut.imm_sel.value)
    assert imm_sel_val == 0b010, (
        f"BEQ (instr=0x{instr_word:08X}) must drive imm_sel to B form (0b010), "
        f"observed imm_sel = 0b{imm_sel_val:03b}"
    )

    # === CO-OBSERVED BR-CLASS DEFAULTS (context only, not new coverage) ===
    # These are verified per harness convention to confirm the settled tuple,
    # but they are NOT claimed as newly covered behavior.
    assert int(dut.reg_write.value) == 0, "BEQ: reg_write must be '0'"
    assert int(dut.wb_sel.value) == 0b00, "BEQ: wb_sel must be '00'"
    assert int(dut.alu_src.value) == 0, "BEQ: alu_src must be '0'"
    assert int(dut.pc_src.value) == 0b00, "BEQ not-taken: pc_src must be '00'"
    assert int(dut.branch_taken.value) == 0, "BEQ not-taken: branch_taken must be '0'"
    assert int(dut.mem_write.value) == 0, "BEQ: mem_write must be '0'"
    assert int(dut.mem_width.value) == 0b00, "BEQ: mem_width must be '00'"
    assert int(dut.load_sel.value) == 0b000, "BEQ: load_sel must be '000'"
    assert int(dut.sys_op.value) == 0b0000, "BEQ: sys_op must be '0000'"
    assert int(dut.illegal.value) == 0, "BEQ: illegal must be '0'"

    # csr_addr is an unconditional pass-through of instr[31:20].
    expected_csr = (instr_word >> 20) & 0xFFF
    observed_csr = int(dut.csr_addr.value)
    assert observed_csr == expected_csr, (
        f"BEQ: csr_addr must pass through instr[31:20], "
        f"expected 0x{expected_csr:03X}, observed 0x{observed_csr:03X}"
    )
