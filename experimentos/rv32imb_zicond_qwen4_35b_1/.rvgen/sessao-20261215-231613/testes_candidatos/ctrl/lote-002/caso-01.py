import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(mnemonic, *args):
    """Minimal RV32IMB_Zicond assembler for ctrl test stimuli.

    Supports the subset of instructions needed by the ctrl test suite.
    Returns a 32-bit integer instruction word.
    """
    if mnemonic == "lw":
        # lw rd, offset(rs1)  -- I-type load
        rd_str, mem_str = args
        rd = int(rd_str[1:])  # 'x1' -> 1
        # Parse offset(rs1): e.g., "0(x2)"
        paren_open = mem_str.index('(')
        paren_close = mem_str.index(')')
        offset = int(mem_str[:paren_open])
        rs1 = int(mem_str[paren_open + 1:paren_close][1:])  # 'x2' -> 2
        # I-type encoding: imm[11:0] | rs1 | funct3 | rd | opcode
        # lw: funct3=010, opcode=0000011 (0x03)
        imm = offset & 0xFFF
        return ((imm & 0xFFF) << 20) | (rs1 << 15) | (0x2 << 12) | (rd << 7) | 0x03
    raise ValueError("Unsupported mnemonic: {}".format(mnemonic))


@cocotb.test()
async def test_reg_write_asserted_for_load(dut):
    """Focal test: a legal register-writing instruction asserts reg_write='1'.

    Stimulus: instr = lw x1, 0(x2) assembled via assemble_rv32imb_zicond.
    Opcode 0000011, funct3 010 -> class LD (register-writing).
    Operand ports held at a fixed non-comparing pair: rs1_data=0xFFFFFFFF,
    rs2_data=0x00000001. Since lw is not a branch, operand values do not
    affect any ctrl output (invariant I10).

    Contract (class LD defaults): reg_write='1', wb_sel="10", alu_src='1',
    imm_sel="000", pc_src="00", branch_taken='0', mem_write='0',
    mem_width="10", load_sel="010".

    Focal observation: reg_write='1'. The remaining class defaults are
    compared against the golden tuple per harness convention but are not
    claimed as newly covered by this case.
    """
    # Assemble the instruction using the legal assembler (no hand-encoding).
    instr_word = assemble_rv32imb_zicond("lw", "x1", "0(x2)")

    # Drive every declared input port to a known value.
    dut.instr.value = instr_word
    dut.rs1_data.value = 0xFFFFFFFF
    dut.rs2_data.value = 0x00000001

    # ctrl is purely combinational: let the delta cycles settle.
    await Timer(1, unit="ps")

    # --- Focal observation: reg_write must be '1' ---
    observed_reg_write = int(dut.reg_write.value)
    assert observed_reg_write == 1, (
        "reg_write for lw (0x{:08X}): expected 1, observed {}".format(
            instr_word, observed_reg_write
        )
    )

    # --- Co-observed class defaults (not claimed as new coverage) ---
    # Golden tuple for class LD, lw (funct3=010):
    # reg_write='1', wb_sel="10", alu_src='1', imm_sel="000", pc_src="00",
    # branch_taken='0', mem_write='0', mem_width="10", load_sel="010"

    observed_wb_sel = int(dut.wb_sel.value)
    assert observed_wb_sel == 0x2, (
        "wb_sel: expected 0x2 (\"10\"), observed 0x{:X}".format(observed_wb_sel)
    )

    observed_alu_src = int(dut.alu_src.value)
    assert observed_alu_src == 1, (
        "alu_src: expected 1, observed {}".format(observed_alu_src)
    )

    observed_imm_sel = int(dut.imm_sel.value)
    assert observed_imm_sel == 0x0, (
        "imm_sel: expected 0x0 (\"000\"), observed 0x{:X}".format(observed_imm_sel)
    )

    observed_pc_src = int(dut.pc_src.value)
    assert observed_pc_src == 0x0, (
        "pc_src: expected 0x0 (\"00\"), observed 0x{:X}".format(observed_pc_src)
    )

    observed_branch_taken = int(dut.branch_taken.value)
    assert observed_branch_taken == 0, (
        "branch_taken: expected 0, observed {}".format(observed_branch_taken)
    )

    observed_mem_write = int(dut.mem_write.value)
    assert observed_mem_write == 0, (
        "mem_write: expected 0, observed {}".format(observed_mem_write)
    )

    observed_mem_width = int(dut.mem_width.value)
    assert observed_mem_width == 0x2, (
        "mem_width: expected 0x2 (\"10\"), observed 0x{:X}".format(observed_mem_width)
    )

    observed_load_sel = int(dut.load_sel.value)
    assert observed_load_sel == 0x2, (
        "load_sel: expected 0x2 (\"010\"), observed 0x{:X}".format(observed_load_sel)
    )
