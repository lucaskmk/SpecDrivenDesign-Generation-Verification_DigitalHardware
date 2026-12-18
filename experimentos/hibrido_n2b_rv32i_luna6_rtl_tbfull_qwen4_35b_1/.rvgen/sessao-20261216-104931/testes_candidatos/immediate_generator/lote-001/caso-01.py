import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(text):
    """Assemble a single RV32I instruction from text like 'addi x0, x0, 1024'.

    Supports the RV32I base integer instruction set.  Register operands may
    use ABI names (zero, ra, sp, …) or x0–x31.  Immediate operands are
    parsed as C-style integer literals (decimal, hex, or negative).

    The returned encoding is masked to 32 bits so that it always fits the
    declared width of the ``instr`` port of the device under test.
    """
    # Tokenize on whitespace AND commas: "addi x0, x0, 1024" becomes
    # ['addi', 'x0', 'x0', '1024'].  The first token is the mnemonic and
    # every remaining token is one operand, so a mnemonic separated from its
    # first operand by a space (instead of a comma) is handled correctly.
    tokens = text.replace(',', ' ').split()
    if not tokens:
        raise ValueError("Empty instruction text")
    mnemonic = tokens[0].lower()
    args = tokens[1:]

    _REG = {
        'zero': 0, 'ra': 1, 'sp': 2, 'gp': 3, 'tp': 4,
        't0': 5, 't1': 6, 't2': 7, 's0': 8, 'fp': 8, 's1': 9,
        'a0': 10, 'a1': 11, 'a2': 12, 'a3': 13, 'a4': 14, 'a5': 15,
        'a6': 16, 'a7': 17, 't3': 28, 't4': 29, 't5': 30, 't6': 31,
    }

    def reg(name):
        name = name.strip().lower()
        if name in _REG:
            return _REG[name]
        if name.startswith('x'):
            return int(name[1:]) & 0x1F
        raise ValueError(f"Unknown register: {name}")

    def imm12(name):
        """Parse a 12-bit immediate (handles negative values via two's complement)."""
        return int(name.strip(), 0) & 0xFFF

    def uimm20(name):
        """Parse a 20-bit U-type immediate."""
        return int(name.strip(), 0) & 0xFFFFF

    def enc(word):
        """Mask an assembled word down to the 32-bit instruction width."""
        return word & 0xFFFFFFFF

    # ---- R-type (opcode 0x33) ----
    _R = {
        'add': (0x00, 0x0), 'sub': (0x20, 0x0),
        'sll': (0x00, 0x1), 'slt': (0x00, 0x2), 'sltu': (0x00, 0x3),
        'xor': (0x00, 0x4), 'srl': (0x00, 0x5), 'sra': (0x20, 0x5),
        'or':  (0x00, 0x6), 'and': (0x00, 0x7),
    }
    if mnemonic in _R:
        f7, f3 = _R[mnemonic]
        rd, rs1, rs2 = reg(args[0]), reg(args[1]), reg(args[2])
        return enc((f7 << 25) | (rs2 << 20) | (rs1 << 15) |
                   (f3 << 12) | (rd << 7) | 0x33)

    # ---- OP-IMM (opcode 0x13) ----
    _OI = {'addi': 0x0, 'slti': 0x2, 'sltiu': 0x3,
           'xori': 0x4, 'ori': 0x6, 'andi': 0x7}
    if mnemonic in _OI:
        f3 = _OI[mnemonic]
        rd, rs1 = reg(args[0]), reg(args[1])
        i = imm12(args[2]) if len(args) > 2 else 0
        return enc((i << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | 0x13)

    # ---- Shift-Immediate (opcode 0x13) ----
    _SH = {'slli': (0x00, 0x1), 'srli': (0x00, 0x5), 'srai': (0x20, 0x5)}
    if mnemonic in _SH:
        f7, f3 = _SH[mnemonic]
        rd, rs1 = reg(args[0]), reg(args[1])
        sh = int(args[2].strip(), 0) & 0x1F if len(args) > 2 else 0
        return enc((f7 << 25) | (sh << 20) | (rs1 << 15) |
                   (f3 << 12) | (rd << 7) | 0x13)

    # ---- Loads (opcode 0x03) ----
    _LD = {'lb': 0x0, 'lh': 0x1, 'lw': 0x2, 'lbu': 0x4, 'lhu': 0x5}
    if mnemonic in _LD:
        f3 = _LD[mnemonic]
        rd, rs1 = reg(args[0]), reg(args[1])
        i = imm12(args[2]) if len(args) > 2 else 0
        return enc((i << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | 0x03)

    # ---- Stores (opcode 0x23) ----
    _ST = {'sb': 0x0, 'sh': 0x1, 'sw': 0x2}
    if mnemonic in _ST:
        f3 = _ST[mnemonic]
        rs2, rs1 = reg(args[0]), reg(args[1])
        i = imm12(args[2]) if len(args) > 2 else 0
        return enc((((i >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) |
                   (f3 << 12) | ((i & 0x1F) << 7) | 0x23)

    # ---- Branches (opcode 0x63) ----
    _BR = {'beq': 0x0, 'bne': 0x1, 'blt': 0x4,
           'bge': 0x5, 'bltu': 0x6, 'bgeu': 0x7}
    if mnemonic in _BR:
        f3 = _BR[mnemonic]
        rs1, rs2 = reg(args[0]), reg(args[1])
        off = int(args[2].strip(), 0) if len(args) > 2 else 0
        # B-type: byte offset with bit 0 always 0.
        # Encode imm[12|10:5] in instr[31|30:25] and imm[4:1|11] in instr[11:8|7].
        b = off & 0x1FFF
        return enc((((b >> 12) & 1) << 31) | (((b >> 5) & 0x3F) << 25) |
                   (rs2 << 20) | (rs1 << 15) | (f3 << 12) |
                   (((b >> 1) & 0xF) << 8) | (((b >> 11) & 1) << 7) | 0x63)

    # ---- LUI (opcode 0x37) ----
    if mnemonic == 'lui':
        rd = reg(args[0])
        u = uimm20(args[1]) if len(args) > 1 else 0
        return enc((u << 12) | (rd << 7) | 0x37)

    # ---- AUIPC (opcode 0x17) ----
    if mnemonic == 'auipc':
        rd = reg(args[0])
        u = uimm20(args[1]) if len(args) > 1 else 0
        return enc((u << 12) | (rd << 7) | 0x17)

    # ---- JAL (opcode 0x6F) ----
    if mnemonic == 'jal':
        rd = reg(args[0])
        off = int(args[1].strip(), 0) if len(args) > 1 else 0
        j = off & 0x1FFFFF
        return enc((((j >> 20) & 1) << 31) | (((j >> 1) & 0x3FF) << 21) |
                   (((j >> 11) & 1) << 20) | (((j >> 12) & 0xFF) << 12) |
                   (rd << 7) | 0x6F)

    # ---- JALR (opcode 0x67) ----
    if mnemonic == 'jalr':
        rd, rs1 = reg(args[0]), reg(args[1])
        i = imm12(args[2]) if len(args) > 2 else 0
        return enc((i << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x67)

    raise ValueError(f"Unknown RV32I mnemonic: {mnemonic}")


@cocotb.test()
async def test_immediate_generator_opcode_independence(dut):
    """All five immediates depend only on their designated source bit
    positions; changing only opcode / non-immediate bits must leave every
    immediate output unchanged."""

    # Two legal RV32I instructions whose bits [31:7] are identical but whose
    # opcode fields differ.  Both use x0 (the zero register) as register
    # operands, so they are unambiguously legal encodings with no reserved or
    # unallocated fields.
    #
    #   addi x0, x0, 1024   ->  opcode 0x13  (OP-IMM)
    #   sub  x0, x0, x0     ->  opcode 0x33  (OP)
    #
    # Because bits [31:7] are held fixed, every I / S / B / U / J immediate
    # source position is preserved; only the opcode changes.
    #
    #   addi x0, x0, 1024 = 0x40000013
    #   sub  x0, x0, x0   = 0x40000033
    #
    instr_a = assemble_rv32i("addi x0, x0, 1024") & 0xFFFFFFFF
    instr_b = assemble_rv32i("sub x0, x0, x0") & 0xFFFFFFFF

    # Stimulus sanity: bits [31:7] must match, opcodes must differ.
    assert (instr_a >> 7) == (instr_b >> 7), (
        f"bits [31:7] must be identical: "
        f"0x{(instr_a >> 7):X} vs 0x{(instr_b >> 7):X}"
    )
    assert (instr_a & 0x7F) != (instr_b & 0x7F), (
        f"opcode fields must differ: "
        f"0x{(instr_a & 0x7F):02X} vs 0x{(instr_b & 0x7F):02X}"
    )

    # Capture all five outputs for the first stimulus.
    dut.instr.value = instr_a
    await Timer(1, unit="ns")
    obs_a = {
        'imm_i': int(dut.imm_i.value),
        'imm_s': int(dut.imm_s.value),
        'imm_b': int(dut.imm_b.value),
        'imm_u': int(dut.imm_u.value),
        'imm_j': int(dut.imm_j.value),
    }

    # Capture all five outputs for the second stimulus.
    dut.instr.value = instr_b
    await Timer(1, unit="ns")
    obs_b = {
        'imm_i': int(dut.imm_i.value),
        'imm_s': int(dut.imm_s.value),
        'imm_b': int(dut.imm_b.value),
        'imm_u': int(dut.imm_u.value),
        'imm_j': int(dut.imm_j.value),
    }

    # All five immediates must be identical between the two stimuli,
    # demonstrating that changing only opcode / non-immediate bits leaves
    # every immediate unchanged.
    for name in ('imm_i', 'imm_s', 'imm_b', 'imm_u', 'imm_j'):
        assert obs_a[name] == obs_b[name], (
            f"{name} changed when only opcode varied: "
            f"expected 0x{obs_a[name]:08X} (instr=0x{instr_a:08X}), "
            f"observed 0x{obs_b[name]:08X} (instr=0x{instr_b:08X})"
        )
