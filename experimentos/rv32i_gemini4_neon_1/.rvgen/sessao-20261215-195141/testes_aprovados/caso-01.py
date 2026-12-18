import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _encode_b(imm: int, rs2: int, rs1: int, funct3: int, opcode: int) -> int:
    return (
        (((imm >> 12) & 0x1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 0x1) << 7)
        | (opcode & 0x7F)
    ) & 0xFFFFFFFF


def _encode_j(imm: int, rd: int, opcode: int) -> int:
    return (
        (((imm >> 20) & 0x1) << 31)
        | (((imm >> 1) & 0x3FF) << 21)
        | (((imm >> 11) & 0x1) << 20)
        | (((imm >> 12) & 0xFF) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    ) & 0xFFFFFFFF


@cocotb.test()
async def test_imm_gen_active_format_boundary_extremes(dut):
    """Verify exact 32-bit boundary immediate extremes across all five active RV32I formats."""
    assembled = assemble_rv32i(
        "addi x5, x6, 0\n"
        "addi x5, x6, 2047\n"
        "addi x5, x6, -2048\n"
        "addi x5, x6, -1\n"
        "sb x6, 0(x5)\n"
        "sb x6, 2047(x5)\n"
        "sb x6, -2048(x5)\n"
        "sb x6, -1(x5)\n"
        "lui x31, 0x0\n"
        "lui x31, 0x7FFFF\n"
        "lui x31, 0x80000\n"
        "lui x31, 0xFFFFF\n"
    )

    assert len(assembled) == 12, (
        f"Expected 12 assembled I/S/U instructions, got {len(assembled)}"
    )

    # Encode B-type and J-type boundary offsets directly so the assembler does
    # not expand numeric branch/jump targets into multi-instruction sequences.
    words = [
        # I-type (addi x5, x6, imm)
        assembled[0x00],
        assembled[0x04],
        assembled[0x08],
        assembled[0x0C],
        # S-type (sb x6, imm(x5))
        assembled[0x10],
        assembled[0x14],
        assembled[0x18],
        assembled[0x1C],
        # B-type (beq x5, x6, imm)
        _encode_b(0x00000000, 0x6, 0x5, 0x0, 0x63),
        _encode_b(0x00000FFE, 0x6, 0x5, 0x0, 0x63),
        _encode_b(0xFFFFF000, 0x6, 0x5, 0x0, 0x63),
        _encode_b(0xFFFFFFFE, 0x6, 0x5, 0x0, 0x63),
        # U-type (lui x31, imm[31:12])
        assembled[0x20],
        assembled[0x24],
        assembled[0x28],
        assembled[0x2C],
        # J-type (jal x5, imm)
        _encode_j(0x00000000, 0x5, 0x6F),
        _encode_j(0x000FFFFE, 0x5, 0x6F),
        _encode_j(0xFFF00000, 0x5, 0x6F),
        _encode_j(0xFFFFFFFE, 0x5, 0x6F),
    ]
    program = {idx * 4: word for idx, word in enumerate(words)}

    boundary_cases = [
        # I-type (imm_sel = 0x0): signed 12-bit range [0xFFFFF800, 0x000007FF]
        ("I-type zero", 0x0, 0x00000000),
        ("I-type max positive", 0x0, 0x000007FF),
        ("I-type min negative", 0x0, 0xFFFFF800),
        ("I-type all-ones", 0x0, 0xFFFFFFFF),
        # S-type (imm_sel = 0x1): signed 12-bit range [0xFFFFF800, 0x000007FF]
        ("S-type zero", 0x1, 0x00000000),
        ("S-type max positive", 0x1, 0x000007FF),
        ("S-type min negative", 0x1, 0xFFFFF800),
        ("S-type all-ones", 0x1, 0xFFFFFFFF),
        # B-type (imm_sel = 0x2): signed even 13-bit range [0xFFFFF000, 0x00000FFE]
        ("B-type zero", 0x2, 0x00000000),
        ("B-type max positive", 0x2, 0x00000FFE),
        ("B-type min negative", 0x2, 0xFFFFF000),
        ("B-type all-ones", 0x2, 0xFFFFFFFE),
        # U-type (imm_sel = 0x3): upper 20 bits verbatim with lower 12 bits forced to 0x000
        ("U-type zero", 0x3, 0x00000000),
        ("U-type max positive", 0x3, 0x7FFFF000),
        ("U-type MSB-only", 0x3, 0x80000000),
        ("U-type all-ones", 0x3, 0xFFFFF000),
        # J-type (imm_sel = 0x4): signed even 21-bit range [0xFFF00000, 0x000FFFFE]
        ("J-type zero", 0x4, 0x00000000),
        ("J-type max positive", 0x4, 0x000FFFFE),
        ("J-type min negative", 0x4, 0xFFF00000),
        ("J-type all-ones", 0x4, 0xFFFFFFFE),
    ]

    assert len(program) == len(boundary_cases), (
        f"Expected {len(boundary_cases)} assembled instructions, got {len(program)}"
    )

    for idx, (label, imm_sel, expected) in enumerate(boundary_cases):
        pc = idx * 4
        instr_word = program[pc]
        dut.instr.value = instr_word
        dut.imm_sel.value = imm_sel
        await Timer(1, unit="ns")

        observed = int(dut.imm.value)
        assert observed == expected, (
            f"[{label}] pc=0x{pc:08X} instr=0x{instr_word:08X} imm_sel=0x{imm_sel:X}: "
            f"expected imm=0x{expected:08X}, got 0x{observed:08X}"
        )
