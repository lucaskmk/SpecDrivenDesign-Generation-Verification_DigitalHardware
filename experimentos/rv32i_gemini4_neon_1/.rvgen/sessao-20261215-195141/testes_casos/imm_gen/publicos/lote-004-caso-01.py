import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


async def _assert_invariance_group(dut, format_name, imm_sel, expected, items):
    """Drive contrasting legal instructions and verify imm stays strictly identical."""
    words = [word for _, word in items]
    assert len(set(words)) == len(words), (
        f"Expected distinct instruction words in {format_name} group "
        f"(imm_sel=0x{imm_sel:X}), got {[f'0x{w:08X}' for w in words]}"
    )

    baseline_label = None
    baseline_observed = None
    for label, instr_word in items:
        dut.instr.value = instr_word
        dut.imm_sel.value = imm_sel
        await Timer(1, unit="ns")

        observed = int(dut.imm.value)
        assert observed == expected, (
            f"{format_name} ({label}) with imm_sel=0x{imm_sel:X} and "
            f"instr=0x{instr_word:08X}: expected imm=0x{expected:08X}, "
            f"got 0x{observed:08X}"
        )

        if baseline_observed is None:
            baseline_label = label
            baseline_observed = observed
        else:
            assert observed == baseline_observed, (
                f"{format_name} invariance violated for imm_sel=0x{imm_sel:X}: "
                f"{label} produced 0x{observed:08X}, expected match with "
                f"{baseline_label} baseline 0x{baseline_observed:08X}"
            )


@cocotb.test()
async def test_imm_gen_non_immediate_bit_isolation(dut):
    """Verify non-immediate instruction bits do not affect imm across all five active formats."""
    dut.instr.value = 0x00000000
    dut.imm_sel.value = 0x0
    await Timer(1, unit="ns")

    # I-type (imm_sel = 0x0): vary opcode, funct3, rs1, and rd while holding instr[31:20] fixed.
    i_zero_prog = assemble_rv32i(
        "lb x0, 0(x0)\n"
        "andi x31, x31, 0\n"
        "and x31, x31, x0"
    )
    await _assert_invariance_group(
        dut,
        format_name="I-type zero",
        imm_sel=0x0,
        expected=0x00000000,
        items=[
            ("lb zero fields", i_zero_prog[0x00000000]),
            ("andi max non-imm fields", i_zero_prog[0x00000004]),
            ("and alternate opcode", i_zero_prog[0x00000008]),
        ],
    )

    i_nonzero_prog = assemble_rv32i(
        "lw x0, -684(x0)\n"
        "lb x1, -684(x2)\n"
        "addi x0, x0, -684\n"
        "andi x31, x31, -684"
    )
    await _assert_invariance_group(
        dut,
        format_name="I-type nonzero",
        imm_sel=0x0,
        expected=0xFFFFFD54,
        items=[
            ("lw load opcode", i_nonzero_prog[0x00000000]),
            ("lb load funct3/regs", i_nonzero_prog[0x00000004]),
            ("addi op-imm opcode", i_nonzero_prog[0x00000008]),
            ("andi max funct3/regs", i_nonzero_prog[0x0000000C]),
        ],
    )

    # S-type (imm_sel = 0x1): vary opcode, funct3, rs1, and rs2 while holding instr[31:25] and instr[11:7] fixed.
    s_zero_prog = assemble_rv32i(
        "sb x0, 0(x0)\n"
        "sw x31, 0(x31)\n"
        "and x0, x31, x31"
    )
    await _assert_invariance_group(
        dut,
        format_name="S-type zero",
        imm_sel=0x1,
        expected=0x00000000,
        items=[
            ("sb zero fields", s_zero_prog[0x00000000]),
            ("sw max regs", s_zero_prog[0x00000004]),
            ("and max non-imm fields", s_zero_prog[0x00000008]),
        ],
    )

    s_nonzero_prog = assemble_rv32i(
        "sb x0, -684(x0)\n"
        "sh x15, -684(x16)\n"
        "sw x31, -684(x31)\n"
        "andi x20, x31, -673"
    )
    await _assert_invariance_group(
        dut,
        format_name="S-type nonzero",
        imm_sel=0x1,
        expected=0xFFFFFD54,
        items=[
            ("sb zero regs", s_nonzero_prog[0x00000000]),
            ("sh mid regs/funct3", s_nonzero_prog[0x00000004]),
            ("sw max regs", s_nonzero_prog[0x00000008]),
            ("andi alternate opcode/max non-imm", s_nonzero_prog[0x0000000C]),
        ],
    )

    # B-type (imm_sel = 0x2): vary opcode, funct3, rs1, and rs2 while holding B-immediate slices fixed.
    b_zero_prog = assemble_rv32i(
        "loopa: beq x0, x0, loopa\n"
        "loopb: bgeu x31, x31, loopb\n"
        "and x0, x31, x31"
    )
    await _assert_invariance_group(
        dut,
        format_name="B-type zero",
        imm_sel=0x2,
        expected=0x00000000,
        items=[
            ("beq zero fields", b_zero_prog[0x00000000]),
            ("bgeu max funct3/regs", b_zero_prog[0x00000004]),
            ("and alternate opcode", b_zero_prog[0x00000008]),
        ],
    )

    b_nonzero_prog = assemble_rv32i(
        "tzero: addi x0, x0, 0\n"
        "tmid: addi x0, x0, 0\n"
        "tmax: addi x0, x0, 0\n"
        "beq x0, x0, tzero\n"
        "blt x10, x21, tmid\n"
        "bgeu x31, x31, tmax\n"
        "sb x31, -11(x31)"
    )
    await _assert_invariance_group(
        dut,
        format_name="B-type nonzero",
        imm_sel=0x2,
        expected=0xFFFFFFF4,
        items=[
            ("beq zero regs", b_nonzero_prog[0x0000000C]),
            ("blt mid funct3/regs", b_nonzero_prog[0x00000010]),
            ("bgeu max funct3/regs", b_nonzero_prog[0x00000014]),
            ("sb alternate opcode", b_nonzero_prog[0x00000018]),
        ],
    )

    # U-type (imm_sel = 0x3): vary opcode and rd while holding instr[31:12] fixed.
    u_zero_prog = assemble_rv32i(
        "auipc x0, 0\n"
        "lui x31, 0\n"
        "loopj: jal x31, loopj"
    )
    await _assert_invariance_group(
        dut,
        format_name="U-type zero",
        imm_sel=0x3,
        expected=0x00000000,
        items=[
            ("auipc zero rd", u_zero_prog[0x00000000]),
            ("lui max rd", u_zero_prog[0x00000004]),
            ("jal alternate opcode/max rd", u_zero_prog[0x00000008]),
        ],
    )

    u_nonzero_prog = assemble_rv32i(
        "auipc x0, 370085\n"
        "lui x12, 370085\n"
        "auipc x19, 370085\n"
        "lui x31, 370085"
    )
    await _assert_invariance_group(
        dut,
        format_name="U-type nonzero",
        imm_sel=0x3,
        expected=0x5A5A5000,
        items=[
            ("auipc rd 0x00", u_nonzero_prog[0x00000000]),
            ("lui rd 0x0C", u_nonzero_prog[0x00000004]),
            ("auipc rd 0x13", u_nonzero_prog[0x00000008]),
            ("lui rd 0x1F", u_nonzero_prog[0x0000000C]),
        ],
    )

    # J-type (imm_sel = 0x4): vary opcode and rd while holding instr[31:12] fixed.
    j_zero_prog = assemble_rv32i(
        "loopa: jal x0, loopa\n"
        "loopb: jal x31, loopb\n"
        "auipc x0, 0\n"
        "lui x31, 0"
    )
    await _assert_invariance_group(
        dut,
        format_name="J-type zero",
        imm_sel=0x4,
        expected=0x00000000,
        items=[
            ("jal zero rd", j_zero_prog[0x00000000]),
            ("jal max rd", j_zero_prog[0x00000004]),
            ("auipc alternate opcode", j_zero_prog[0x00000008]),
            ("lui alternate opcode/max rd", j_zero_prog[0x0000000C]),
        ],
    )

    j_pos_prog = assemble_rv32i(
        "jal x0, tfwdzero\n"
        "jal x31, tfwdmax\n"
        "auipc x0, 5120\n"
        "lui x31, 5120\n"
        "addi x0, x0, 0\n"
        "tfwdzero: addi x0, x0, 0\n"
        "tfwdmax: addi x0, x0, 0"
    )
    await _assert_invariance_group(
        dut,
        format_name="J-type nonzero positive",
        imm_sel=0x4,
        expected=0x00000014,
        items=[
            ("jal rd 0x00", j_pos_prog[0x00000000]),
            ("jal rd 0x1F", j_pos_prog[0x00000004]),
            ("auipc alternate opcode", j_pos_prog[0x00000008]),
            ("lui alternate opcode/max rd", j_pos_prog[0x0000000C]),
        ],
    )

    j_neg_prog = assemble_rv32i(
        "tbackzero: addi x0, x0, 0\n"
        "tbackmax: addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "jal x0, tbackzero\n"
        "jal x31, tbackmax"
    )
    await _assert_invariance_group(
        dut,
        format_name="J-type nonzero negative",
        imm_sel=0x4,
        expected=0xFFFFFFF4,
        items=[
            ("jal back rd 0x00", j_neg_prog[0x0000000C]),
            ("jal back rd 0x1F", j_neg_prog[0x00000010]),
        ],
    )
