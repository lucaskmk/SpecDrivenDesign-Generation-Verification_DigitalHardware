import cocotb
from cocotb.triggers import Timer


def assemble_rv32imcb_zicond_zicsr(opcode, rd, imm):
    """Minimal legal-source assembler for U-type words.

    Constructs a 32-bit instruction word from explicit fields according to
    the canonical construction formula:
        (imm[19:0] << 12) | (rd[4:0] << 7) | opcode[6:0]
    Only the U-type layout is exercised here; the function is kept generic
    enough to accept the canonical anchor field choices.
    """
    return ((imm & 0xFFFFF) << 12) | ((rd & 0x1F) << 7) | (opcode & 0x7F)


@cocotb.test()
async def test_u_type_upper_immediate_selects_u_form(dut):
    # Focal causal behavior: a legal upper-immediate word of the U-type
    # opcode class drives imm_sel to the U immediate form ("011") in the
    # same settled combination as the remaining U-class defaults, with zero
    # latency and with no dependence on the operand ports or on any prior
    # stimulus.
    #
    # Stimulus: one legal upper-immediate word (LUI x1, #0) produced from
    # explicit instruction fields by the legal source assembler using the
    # canonical anchor field choices for that class (rd = x1, imm = 0).
    # Both operand ports are held at the fixed non-comparing pair used
    # throughout the accumulated suite (rs1_data = 0xFFFFFFFF,
    # rs2_data = 0x00000001) because a U-type word is not operand-sensitive.
    #
    # ctrl is purely combinational and has no clk or rst port, so driving
    # all three inputs and waiting one settling interval is sufficient.

    # Canonical anchor for U-type: LUI x1, #0 -> opcode 0x37, rd = 1, imm = 0
    instr_word = assemble_rv32imcb_zicond_zicsr(0x37, 1, 0)

    # Drive all declared input ports
    dut.instr.value = instr_word
    dut.rs1_data.value = 0xFFFFFFFF
    dut.rs2_data.value = 0x00000001

    # Advance one settling interval (zero-latency combinational decode)
    await Timer(1, unit="ns")

    # Focal observation: imm_sel must equal the U immediate form ("011")
    observed_imm_sel = int(dut.imm_sel.value)
    assert observed_imm_sel == 0b011, (
        f"U-type upper-immediate word (instr = 0x{instr_word:08X}) must "
        f"select imm_sel = 0b011 (U form), observed imm_sel = 0b{observed_imm_sel:03b}"
    )

    # Co-observed U-class defaults (compared per harness convention but not
    # claimed as new coverage). These confirm the full settled tuple.
    assert int(dut.reg_write.value) == 1, (
        "U-class default: reg_write must be asserted"
    )
    assert int(dut.wb_sel.value) == 0b00, (
        "U-class default: wb_sel must be at ALU-result code (00)"
    )
    assert int(dut.alu_src.value) == 1, (
        "U-class default: alu_src must be at immediate-operand code (1)"
    )
    assert int(dut.pc_src.value) == 0b00, (
        "U-class default: pc_src must be at sequential-successor code (00)"
    )
    assert int(dut.branch_taken.value) == 0, (
        "U-class default: branch_taken must be de-asserted"
    )
    assert int(dut.mem_write.value) == 0, (
        "U-class default: mem_write must be de-asserted"
    )
    assert int(dut.mem_width.value) == 0b00, (
        "U-class default: mem_width must be at byte code (00)"
    )
    assert int(dut.load_sel.value) == 0b000, (
        "U-class default: load_sel must be at LB code (000)"
    )
    assert int(dut.sys_op.value) == 0b0000, (
        "U-class default: sys_op must be at none code (0000)"
    )
    assert int(dut.illegal.value) == 0, (
        "U-class default: illegal must be de-asserted for a legal word"
    )

    # Co-observed pass-through: csr_addr reflects the upper field of the
    # instruction word unchanged (defined but not consumed for this class).
    expected_csr_addr = (instr_word >> 20) & 0xFFF
    observed_csr_addr = int(dut.csr_addr.value)
    assert observed_csr_addr == expected_csr_addr, (
        f"csr_addr must pass through instr[31:20] unchanged: "
        f"expected 0x{expected_csr_addr:03X}, observed 0x{observed_csr_addr:03X}"
    )
