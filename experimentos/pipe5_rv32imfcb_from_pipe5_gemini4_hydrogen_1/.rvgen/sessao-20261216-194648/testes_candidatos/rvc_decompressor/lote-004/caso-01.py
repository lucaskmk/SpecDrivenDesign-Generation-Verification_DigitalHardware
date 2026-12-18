import cocotb
from cocotb.triggers import Timer


def _parse_reg(token: str) -> int:
    name = token.strip().lower()
    abi_map = {
        "zero": 0x0,
        "ra": 0x1,
        "sp": 0x2,
        "gp": 0x3,
        "tp": 0x4,
        "t0": 0x5,
        "t1": 0x6,
        "t2": 0x7,
        "s0": 0x8,
        "fp": 0x8,
        "s1": 0x9,
        "a0": 0xA,
        "a1": 0xB,
        "a2": 0xC,
        "a3": 0xD,
        "a4": 0xE,
        "a5": 0xF,
        "a6": 0x10,
        "a7": 0x11,
        "s2": 0x12,
        "s3": 0x13,
        "s4": 0x14,
        "s5": 0x15,
        "s6": 0x16,
        "s7": 0x17,
        "s8": 0x18,
        "s9": 0x19,
        "s10": 0x1A,
        "s11": 0x1B,
        "t3": 0x1C,
        "t4": 0x1D,
        "t5": 0x1E,
        "t6": 0x1F,
    }
    if name in abi_map:
        return abi_map[name]
    if name.startswith("x") and name[1:].isdigit():
        idx = int(name[1:])
        if 0x0 <= idx <= 0x1F:
            return idx
    raise ValueError(f"Unsupported register operand: {token!r}")


def assemble_rv32imfcb_zicond_zicsr(source: str) -> int:
    """Assemble a single RV32I SUB or RV32C Quadrant 1 C.SUB instruction."""
    cleaned = source.split("#", 1)[0].strip()
    parts = [tok for tok in cleaned.replace(",", " ").split() if tok]
    if not parts:
        raise ValueError("Empty assembly source")

    mnemonic = parts[0].lower()
    if mnemonic == "sub" and len(parts) == 4:
        rd = _parse_reg(parts[1])
        rs1 = _parse_reg(parts[2])
        rs2 = _parse_reg(parts[3])
        funct7 = 0x20
        funct3 = 0x0
        opcode = 0x33
        return (
            ((funct7 & 0x7F) << 25)
            | ((rs2 & 0x1F) << 20)
            | ((rs1 & 0x1F) << 15)
            | ((funct3 & 0x7) << 12)
            | ((rd & 0x1F) << 7)
            | (opcode & 0x7F)
        )

    if mnemonic == "c.sub" and len(parts) == 3:
        rd_full = _parse_reg(parts[1])
        rs2_full = _parse_reg(parts[2])
        if not (0x8 <= rd_full <= 0xF and 0x8 <= rs2_full <= 0xF):
            raise ValueError(f"C.SUB requires x8..x15 registers, got {parts[1:]}")
        rd_prime = rd_full - 0x8
        rs2_prime = rs2_full - 0x8
        funct3 = 0x4
        arith_sel = 0x3
        funct2 = 0x0
        quadrant = 0x1
        return (
            ((funct3 & 0x7) << 13)
            | ((arith_sel & 0x7) << 10)
            | ((rd_prime & 0x7) << 7)
            | ((funct2 & 0x3) << 5)
            | ((rs2_prime & 0x7) << 2)
            | (quadrant & 0x3)
        )

    raise ValueError(f"Unsupported instruction in standalone assembler: {source!r}")


@cocotb.test()
async def test_rvc_decompressor_q1_c_sub_prime_regs(dut):
    """Verify Quadrant 1 C.SUB prime register expansion (rd' and rs2' in x8..x15)."""
    c_sub_halfword = assemble_rv32imfcb_zicond_zicsr("c.sub x11, x13") & 0x0000FFFF
    expected_sub_32 = assemble_rv32imfcb_zicond_zicsr("sub x11, x11, x13")
    expected_rd = 0x0B
    expected_rs1 = 0x0B
    expected_rs2 = 0x0D

    dut.instr_raw.value = c_sub_halfword
    await Timer(1, unit="ns")

    obs_is_compressed = int(dut.is_compressed.value)
    obs_illegal_c = int(dut.illegal_c.value)
    obs_instr_32 = int(dut.instr_32.value)

    assert obs_is_compressed == 1, (
        f"Expected is_compressed=1 for C.SUB (0x{c_sub_halfword:08X}), "
        f"got {obs_is_compressed}"
    )
    assert obs_illegal_c == 0, (
        f"Expected illegal_c=0 for C.SUB (0x{c_sub_halfword:08X}), "
        f"got {obs_illegal_c}"
    )

    obs_rd = (obs_instr_32 >> 7) & 0x1F
    obs_rs1 = (obs_instr_32 >> 15) & 0x1F
    obs_rs2 = (obs_instr_32 >> 20) & 0x1F

    assert (obs_rd, obs_rs1, obs_rs2) == (expected_rd, expected_rs1, expected_rs2), (
        f"Expected prime register expansion (rd=0x{expected_rd:02X}, "
        f"rs1=0x{expected_rs1:02X}, rs2=0x{expected_rs2:02X}), "
        f"got (rd=0x{obs_rd:02X}, rs1=0x{obs_rs1:02X}, rs2=0x{obs_rs2:02X}) "
        f"in instr_32=0x{obs_instr_32:08X}"
    )
    assert obs_instr_32 == expected_sub_32, (
        f"Expected canonical SUB instr_32=0x{expected_sub_32:08X}, "
        f"got 0x{obs_instr_32:08X}"
    )
