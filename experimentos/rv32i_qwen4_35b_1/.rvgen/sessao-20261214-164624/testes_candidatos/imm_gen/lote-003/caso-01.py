import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(mnemonic, rs1=0, rs2=0, rd=0, imm=0):
    """Assemble a legal RV32I instruction word from source-level fields.

    Supports the RV32I base integer instruction set.  For store instructions
    (``sb``, ``sh``, ``sw``), ``rs2`` is the source data register, ``rs1`` is
    the base address register, and ``imm`` is the signed byte offset.  The
    returned value is the exact 32-bit instruction word; no hand-encoding of
    nonzero instruction bits is performed by callers.
    """

    # Major-format opcodes.
    OP = 0x33
    OP_IMM = 0x13
    STORE = 0x23
    LOAD = 0x03
    BRANCH = 0x63
    LUI = 0x37
    AUIPC = 0x17
    JAL = 0x6F
    JALR = 0x67

    def mask(value, bits):
        """Mask an integer to a given bit width (two's-complement safe)."""
        return value & ((1 << bits) - 1)

    # R-type: mnemonic -> (funct3, funct7)
    r_map = {
        "add": (0x0, 0x00), "sub": (0x0, 0x20),
        "sll": (0x1, 0x00), "slt": (0x2, 0x00), "sltu": (0x3, 0x00),
        "xor": (0x4, 0x00), "srl": (0x5, 0x00), "sra": (0x5, 0x20),
        "or": (0x6, 0x00), "and": (0x7, 0x00),
    }
    if mnemonic in r_map:
        f3, f7 = r_map[mnemonic]
        return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | OP

    # I-type ALU operations: mnemonic -> funct3
    i_alu_map = {
        "addi": 0x0, "slti": 0x2, "sltiu": 0x3,
        "xori": 0x4, "ori": 0x6, "andi": 0x7,
    }
    if mnemonic in i_alu_map:
        f3 = i_alu_map[mnemonic]
        return (mask(imm, 12) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | OP_IMM

    # I-type shift operations: mnemonic -> (funct3, funct7)
    i_shift_map = {
        "slli": (0x1, 0x00), "srli": (0x5, 0x00), "srai": (0x5, 0x20),
    }
    if mnemonic in i_shift_map:
        f3, f7 = i_shift_map[mnemonic]
        return (f7 << 25) | ((imm & 0x1F) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | OP_IMM

    # Loads: mnemonic -> funct3
    load_map = {"lb": 0x0, "lh": 0x1, "lw": 0x2, "lbu": 0x4, "lhu": 0x5}
    if mnemonic in load_map:
        f3 = load_map[mnemonic]
        return (mask(imm, 12) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | LOAD

    # Stores (S-type): mnemonic -> funct3
    store_map = {"sb": 0x0, "sh": 0x1, "sw": 0x2}
    if mnemonic in store_map:
        f3 = store_map[mnemonic]
        imm_val = mask(imm, 12)
        imm_hi = (imm_val >> 5) & 0x7F   # instr(31:25) = imm[11:5]
        imm_lo = imm_val & 0x1F          # instr(11:7)  = imm[4:0]
        return (imm_hi << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (imm_lo << 7) | STORE

    # Branches (B-type): mnemonic -> funct3
    branch_map = {"beq": 0x0, "bne": 0x1, "blt": 0x4, "bge": 0x5, "bltu": 0x6, "bgeu": 0x7}
    if mnemonic in branch_map:
        f3 = branch_map[mnemonic]
        imm_val = mask(imm, 13)
        return (
            (((imm_val >> 12) & 0x1) << 31) |
            (((imm_val >> 5) & 0x3F) << 25) |
            (rs2 << 20) |
            (rs1 << 15) |
            (f3 << 12) |
            (((imm_val >> 1) & 0xF) << 8) |
            (((imm_val >> 11) & 0x1) << 7) |
            BRANCH
        )

    # U-type
    if mnemonic == "lui":
        return (mask(imm, 20) << 12) | (rd << 7) | LUI
    if mnemonic == "auipc":
        return (mask(imm, 20) << 12) | (rd << 7) | AUIPC

    # J-type
    if mnemonic == "jal":
        imm_val = mask(imm, 21)
        return (
            (((imm_val >> 20) & 0x1) << 31) |
            (((imm_val >> 12) & 0xFF) << 12) |
            (((imm_val >> 11) & 0x1) << 20) |
            (((imm_val >> 1) & 0x3FF) << 21) |
            (rd << 7) |
            JAL
        )

    if mnemonic == "jalr":
        return (mask(imm, 12) << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | JALR

    raise ValueError(f"Unsupported RV32I mnemonic: {mnemonic}")


@cocotb.test()
async def test_imm_s_sign_extension(dut):
    # imm_gen is purely combinational: it declares no clk, no rst, and no
    # enable.  Drive the sole input port to a stable, fully defined legal
    # RV32I store instruction word and sample the public imm_s output after
    # combinational settling.
    #
    # Focal behavior (control class C-S, operation O2): imm_s is the exact
    # 32-bit two's-complement sign extension of the twelve-bit S-type source
    # formed by instr(31:25) (immediate bits 11:5) above instr(11:7)
    # (immediate bits 4:0), with the sign bit taken from instr(31).
    #
    # Stimulus: sw x0, -1(x0).  The S-type immediate is -1, which is
    # non-zero and negative, so the most significant source bit instr(31) is
    # set.  The register/opcode fields are chosen so that the resulting S
    # source value differs from the I-, B-, U- and J-source values of the
    # very same word, making this a discriminating witness for the S-type
    # split-source repack rather than a reuse of the contiguous I slice.
    instr_word = assemble_rv32i("sw", rs1=0, rs2=0, imm=-1)
    dut.instr.value = instr_word

    # Allow combinational settling.  No clock edge is involved; the entity
    # has no clk port.
    await Timer(1, unit="ns")

    # Derive the expected imm_s directly from the normative bit map, never
    # from a copied vector table:
    #   S source = instr(31:25) || instr(11:7)   (12 bits)
    #   imm_s    = sign-extend(S source, 12) to 32 bits
    s_source = (((instr_word >> 25) & 0x7F) << 5) | ((instr_word >> 7) & 0x1F)
    if s_source & 0x800:
        expected_imm_s = (s_source - 0x1000) & 0xFFFFFFFF
    else:
        expected_imm_s = s_source & 0xFFFFFFFF

    observed_imm_s = int(dut.imm_s.value)
    assert observed_imm_s == expected_imm_s, (
        f"expected imm_s=0x{expected_imm_s:08X}, "
        f"observed imm_s=0x{observed_imm_s:08X}"
    )

    # Record the remaining immediate outputs for this word.  These readings
    # are diagnostic context only: they are not asserted and do not count as
    # newly covered behavior.  No structural-invariant claim is made beyond
    # the single imm_s value above.
    recorded_imm_i = int(dut.imm_i.value)
    recorded_imm_b = int(dut.imm_b.value)
    recorded_imm_u = int(dut.imm_u.value)
    recorded_imm_j = int(dut.imm_j.value)
    # Intentionally no assertions on imm_i, imm_b, imm_u, or imm_j.
