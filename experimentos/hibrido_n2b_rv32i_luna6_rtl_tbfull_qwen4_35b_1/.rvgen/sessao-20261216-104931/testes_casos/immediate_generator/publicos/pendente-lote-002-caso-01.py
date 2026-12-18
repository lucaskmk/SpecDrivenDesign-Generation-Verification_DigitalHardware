import cocotb
from cocotb.triggers import Timer


def _parse_reg(tok):
    tok = tok.strip()
    if tok and tok[0] in ('x', 'X'):
        return int(tok[1:])
    return int(tok)


def _parse_imm(tok):
    tok = tok.strip()
    if tok[:2] in ('0x', '0X'):
        return int(tok, 16)
    return int(tok)


def assemble_rv32i(asm):
    """Assemble one RV32I instruction into a 32-bit word.

    Minimal assembler supporting the I-type ADDI form used by this test:
        "addi rd, rs1, imm"
    Registers may be written as x0..x31 or as plain integers; the immediate
    may be decimal or hexadecimal (0x...).
    """
    # Split on commas first: the mnemonic and rd share the first field.
    fields = [p.strip() for p in asm.split(',')]
    head = fields[0].split()
    mnem = head[0]
    if mnem != 'addi':
        raise ValueError(f"assemble_rv32i: unsupported mnemonic '{mnem}'")
    if len(head) < 2:
        raise ValueError(f"assemble_rv32i: missing rd operand in '{asm}'")
    rd = _parse_reg(head[1])
    rs1 = _parse_reg(fields[1])
    imm = _parse_imm(fields[2])
    # I-type encoding: imm[11:0] | rs1 | funct3 | rd | opcode
    # ADDI: funct3 = 0b000, opcode = 0b0010011 (0x13)
    return ((imm & 0xFFF) << 20) | ((rs1 & 0x1F) << 15) | ((rd & 0x1F) << 7) | 0x13


@cocotb.test()
async def test_immediate_generator_zero_sign_extension(dut):
    # Focal behavior: with instr(31) = 0 every sign-extension region is
    # zero-filled, while the mapped source bits and the fixed-zero bits
    # (imm_b(0), imm_j(0), imm_u(11:0)) retain their prescribed values.
    # Drive a legal RV32I ADDI whose bit 31 is 0 and whose immediate source
    # fields are distinct and non-palindromic.
    instr_val = assemble_rv32i("addi x7, x6, 0x5A3")
    assert (instr_val >> 31) & 1 == 0, (
        f"test vector must have instr(31) = 0, got 0x{instr_val:08X}"
    )

    dut.instr.value = instr_val & 0xFFFFFFFF
    await Timer(1, unit="ns")

    # Independent reference calculation from the contract bit equations.
    i = instr_val
    sign = (i >> 31) & 1
    sext = 0xFFFFFFFF if sign else 0x00000000

    imm_i = ((i >> 20) & 0xFFF) | (sext & 0xFFFFF000)
    imm_s = ((i >> 7) & 0x1F) | (((i >> 25) & 0x7F) << 5) | (sext & 0xFFFFF800)
    imm_b = (((i >> 8) & 0xF) << 1) | (((i >> 25) & 0x3F) << 5) | \
            (((i >> 7) & 1) << 11) | (((i >> 31) & 1) << 12) | (sext & 0xFFFFE000)
    imm_u = i & 0xFFFFF000
    imm_j = (((i >> 21) & 0x3FF) << 1) | (((i >> 20) & 1) << 11) | \
            (i & 0x000FF000) | (((i >> 31) & 1) << 20) | (sext & 0xFFE00000)

    # cocotb 2: LogicArray has no .int attribute; use int(<LogicArray>).
    obs_i = int(dut.imm_i.value)
    obs_s = int(dut.imm_s.value)
    obs_b = int(dut.imm_b.value)
    obs_u = int(dut.imm_u.value)
    obs_j = int(dut.imm_j.value)

    assert (
        obs_i == imm_i and
        obs_s == imm_s and
        obs_b == imm_b and
        obs_u == imm_u and
        obs_j == imm_j
    ), (
        f"expected imm_i=0x{imm_i:08X} imm_s=0x{imm_s:08X} imm_b=0x{imm_b:08X} "
        f"imm_u=0x{imm_u:08X} imm_j=0x{imm_j:08X}, observed "
        f"imm_i=0x{obs_i:08X} imm_s=0x{obs_s:08X} "
        f"imm_b=0x{obs_b:08X} imm_u=0x{obs_u:08X} imm_j=0x{obs_j:08X}"
    )
