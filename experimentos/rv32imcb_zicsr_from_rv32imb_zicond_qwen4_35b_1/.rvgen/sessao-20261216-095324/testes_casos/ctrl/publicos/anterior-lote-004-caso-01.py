import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(funct7, rs2, rs1, funct3, rd, opcode):
    """Assemble a legal RV32IMB_Zicond instruction word from explicit fields.

    Uses the canonical construction formula:
      (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode
    """
    return (
        (funct7 & 0x7F) << 25
        | (rs2 & 0x1F) << 20
        | (rs1 & 0x1F) << 15
        | (funct3 & 0x7) << 12
        | (rd & 0x1F) << 7
        | (opcode & 0x7F)
    )


@cocotb.test()
async def test_class_r_alu_src_register_operand(dut):
    """Focal causal behavior: opcode class R (OP, 0x33) drives alu_src to the
    register-operand code ('0') in the same settled combination as the remaining
    R-class defaults, with zero latency and no dependence on operand ports.

    Stimulus: one legal class-R word from the ADD row of opcode 0110011,
    assembled from explicit fields by the legal RV32IMB_Zicond assembler.
    Both operand ports are held at one fixed non-comparing pair for the whole case.

    Focal assertion: alu_src == '0' (register operand).
    Co-observed R-class defaults (not counted as newly covered):
      reg_write='1', wb_sel="00", imm_sel="000", pc_src="00",
      branch_taken='0', mem_write='0', mem_width="00", load_sel="000".
    """
    # Build the ADD instruction from explicit fields (no hand-encoded word).
    # ADD x1, x2, x3: funct7=0x00, rs2=3, rs1=2, funct3=0x0, rd=1, opcode=0x33
    instr_word = assemble_rv32imb_zicond(
        funct7=0x00,
        rs2=3,
        rs1=2,
        funct3=0x0,
        rd=1,
        opcode=0x33,
    )

    # Drive every declared input port to a known value.
    # Fixed non-comparing operand pair; class-R outputs are operand-independent.
    dut.instr.value = instr_word
    dut.rs1_data.value = 0xFFFFFFFF
    dut.rs2_data.value = 0x00000001

    # ctrl is purely combinational and memoryless: let delta cycles settle.
    await Timer(1, unit="ps")

    # ---- Focal assertion: alu_src takes the register-operand code ----
    observed_alu_src = int(dut.alu_src.value)
    expected_alu_src = 0  # '0' = rs2 (register operand)
    assert observed_alu_src == expected_alu_src, (
        "alu_src for class-R ADD (0x{:08X}): expected 0x0 (register operand), "
        "observed 0x{:X}".format(instr_word, observed_alu_src)
    )

    # ---- Co-observed R-class defaults (context only, not new coverage) ----
    # R-class golden tuple: reg_write=1, wb_sel=00, alu_src=0, imm_sel=000,
    #                       pc_src=00, branch_taken=0, mem_write=0,
    #                       mem_width=00, load_sel=000

    observed_reg_write = int(dut.reg_write.value)
    assert observed_reg_write == 1, (
        "reg_write for class-R ADD: expected 0x1, observed 0x{:X}".format(
            observed_reg_write
        )
    )

    observed_wb_sel = int(dut.wb_sel.value)
    assert observed_wb_sel == 0x0, (
        "wb_sel for class-R ADD: expected 0x0 (\"00\", ALU result), "
        "observed 0x{:X}".format(observed_wb_sel)
    )

    observed_imm_sel = int(dut.imm_sel.value)
    assert observed_imm_sel == 0x0, (
        "imm_sel for class-R ADD: expected 0x0 (\"000\"), "
        "observed 0x{:X}".format(observed_imm_sel)
    )

    observed_pc_src = int(dut.pc_src.value)
    assert observed_pc_src == 0x0, (
        "pc_src for class-R ADD: expected 0x0 (\"00\", pc+4), "
        "observed 0x{:X}".format(observed_pc_src)
    )

    observed_branch_taken = int(dut.branch_taken.value)
    assert observed_branch_taken == 0, (
        "branch_taken for class-R ADD: expected 0x0, "
        "observed 0x{:X}".format(observed_branch_taken)
    )

    observed_mem_write = int(dut.mem_write.value)
    assert observed_mem_write == 0, (
        "mem_write for class-R ADD: expected 0x0, "
        "observed 0x{:X}".format(observed_mem_write)
    )

    observed_mem_width = int(dut.mem_width.value)
    assert observed_mem_width == 0x0, (
        "mem_width for class-R ADD: expected 0x0 (\"00\"), "
        "observed 0x{:X}".format(observed_mem_width)
    )

    observed_load_sel = int(dut.load_sel.value)
    assert observed_load_sel == 0x0, (
        "load_sel for class-R ADD: expected 0x0 (\"000\"), "
        "observed 0x{:X}".format(observed_load_sel)
    )
