import cocotb
from cocotb.triggers import Timer


def assemble_rv32imcb_zicond_zicsr(mnemonic, *args, labels=None):
    """Legal-source assembler for one RV32IMCB_Zicond_Zicsr instruction word.

    This isolated module exercises only the FENCE / architectural-NOP class,
    so the dispatcher implements that class and rejects every other mnemonic
    rather than silently emitting a wrong encoding.  Branch/JAL label
    resolution is part of the assembler contract but is unused by this test.
    """
    if labels is None:
        labels = {}

    def _resolve(target):
        # Branch/JAL targets may be given as labels; FENCE has no target field.
        if isinstance(target, str):
            return labels[target]
        return target

    if mnemonic == "fence":
        # Canonical FN-class anchor field choices: rd = rs1 = control = 0,
        # funct3 = 000, opcode = 0001111.  The word is built field by field
        # (never hand-encoded as a hex literal).
        opcode = 0x0F    # 0001111
        funct3 = 0x0     # 000
        rd = 0x0
        rs1 = 0x0
        control = 0x0    # bits [31:20]: fm/pred/succ ordering fields, anchor = 0
        word = (
            ((control & 0xFFF) << 20)
            | ((rs1 & 0x1F) << 15)
            | ((funct3 & 0x7) << 12)
            | ((rd & 0x1F) << 7)
            | opcode
        )
        return word

    raise NotImplementedError(
        f"assemble_rv32imcb_zicond_zicsr: mnemonic {mnemonic!r} is outside "
        f"the scope of this isolated ctrl test"
    )


@cocotb.test()
async def test_fence_nop_class_emits_sys_op_0xa(dut):
    # Focal causal behavior: a legal fence-family word of the funct3-zero row
    # (architectural NOP) drives sys_op to the NOP code 0xA in the same
    # settled combination as the remaining FN class defaults, with illegal
    # de-asserted and zero latency.  ctrl is purely combinational and has no
    # clk/rst port, so one stimulus plus one settling interval is the entire
    # witness: no prior state, no ordering dependence, and the operand ports
    # are held at the suite's fixed non-comparing pair (they do not influence
    # any FN-class output).
    instr = assemble_rv32imcb_zicond_zicsr("fence")

    # Mechanical field verification of the assembled word against the FN
    # anchor: opcode 0001111, funct3 000, rd = rs1 = upper field = 0.
    opcode = instr & 0x7F
    funct3 = (instr >> 12) & 0x7
    rd = (instr >> 7) & 0x1F
    rs1 = (instr >> 15) & 0x1F
    upper = (instr >> 20) & 0xFFF
    assert opcode == 0x0F, (
        f"FENCE anchor must carry opcode 0x0F (0001111), observed 0x{opcode:x}"
    )
    assert funct3 == 0x0, (
        f"FENCE anchor must carry funct3 0x0 (000), observed 0x{funct3:x}"
    )
    assert rd == 0x0, (
        f"FENCE anchor must carry rd 0x0, observed 0x{rd:x}"
    )
    assert rs1 == 0x0, (
        f"FENCE anchor must carry rs1 0x0, observed 0x{rs1:x}"
    )
    assert upper == 0x0, (
        f"FENCE anchor must carry upper field 0x000, observed 0x{upper:x}"
    )

    # Drive all three input ports.  Operands are held at the fixed
    # non-comparing pair used across the suite.
    dut.instr.value = instr
    dut.rs1_data.value = 0xFFFFFFFF
    dut.rs2_data.value = 0x00000001

    # One settling interval; ctrl has zero latency and no clock.
    await Timer(1, unit="ns")

    # Sample all twelve outputs.
    reg_write = int(dut.reg_write.value)
    wb_sel = int(dut.wb_sel.value)
    alu_src = int(dut.alu_src.value)
    imm_sel = int(dut.imm_sel.value)
    pc_src = int(dut.pc_src.value)
    branch_taken = int(dut.branch_taken.value)
    mem_write = int(dut.mem_write.value)
    mem_width = int(dut.mem_width.value)
    load_sel = int(dut.load_sel.value)
    illegal = int(dut.illegal.value)
    sys_op = int(dut.sys_op.value)
    csr_addr = int(dut.csr_addr.value)

    # Focal observation: the fence/NOP class emits sys_op = 0xA.
    assert sys_op == 0xA, (
        f"legal funct3-zero fence word (instr = 0x{instr:08x}) must decode to "
        f"sys_op = 0xA, observed sys_op = 0x{sys_op:x}"
    )

    # Co-observed (not claimed as new coverage): illegal de-asserted for this
    # legal word, together with the FN class default tuple.
    assert illegal == 0, (
        f"legal fence word must de-assert illegal, observed illegal = {illegal}"
    )
    assert reg_write == 0, (
        f"FN class default reg_write must be 0, observed {reg_write}"
    )
    assert wb_sel == 0x0, (
        f"FN class default wb_sel must be 0x0, observed 0x{wb_sel:x}"
    )
    assert alu_src == 0, (
        f"FN class default alu_src must be 0, observed {alu_src}"
    )
    assert imm_sel == 0x0, (
        f"FN class default imm_sel must be 0x0, observed 0x{imm_sel:x}"
    )
    assert pc_src == 0x0, (
        f"FN class default pc_src must be 0x0, observed 0x{pc_src:x}"
    )
    assert branch_taken == 0, (
        f"FN class default branch_taken must be 0, observed {branch_taken}"
    )
    assert mem_write == 0, (
        f"FN class default mem_write must be 0, observed {mem_write}"
    )
    assert mem_width == 0x0, (
        f"FN class default mem_width must be 0x0, observed 0x{mem_width:x}"
    )
    assert load_sel == 0x0, (
        f"FN class default load_sel must be 0x0, observed 0x{load_sel:x}"
    )

    # Co-observed pass-through: csr_addr equals the upper instruction field.
    assert csr_addr == upper, (
        f"csr_addr must pass through instr[31:20] = 0x{upper:x}, "
        f"observed csr_addr = 0x{csr_addr:x}"
    )
