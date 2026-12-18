import cocotb
from cocotb.triggers import Timer


def drive(dut, a, b, pc, opcode, funct3, funct7):
    dut.a.value = a
    dut.b.value = b
    dut.pc.value = pc
    dut.opcode.value = opcode
    dut.funct3.value = funct3
    dut.funct7.value = funct7


@cocotb.test()
async def test_zbs_zbb_funct7_decode(dut):
    """Exact failure evidence: all 13 instructions whose funct7 comparisons used
    8-character literals against a 7-bit subtype, causing them to fall through
    to result=0.  Covers BSETI/BCLRI/BINVI/ORC.B/BEXTI/RORI/REV8 (OP-IMM) and
    BSET/BCLR/ROL/BINV/BEXT/ROR (OP)."""

    # ---- OP-IMM (opcode=0x13) ----

    # BSETI: funct3=001, funct7=0x14; a=0x00000008, idx=3 (a[3]=1) -> 0x00000008
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x13, 0x1, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000008, f"BSETI(a=0x00000008,idx=3): expected 0x00000008, got 0x{got:08X}"

    # BSETI: a=0x00000000, idx=3 -> 0x00000008
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x13, 0x1, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000008, f"BSETI(a=0x00000000,idx=3): expected 0x00000008, got 0x{got:08X}"

    # BCLRI: funct3=001, funct7=0x24; a=0x00000008, idx=3 -> 0x00000000
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x13, 0x1, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BCLRI(a=0x00000008,idx=3): expected 0x00000000, got 0x{got:08X}"

    # BCLRI: a=0x00000000, idx=3 -> 0x00000000
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x13, 0x1, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BCLRI(a=0x00000000,idx=3): expected 0x00000000, got 0x{got:08X}"

    # BINVI: funct3=001, funct7=0x34; a=0x00000008, idx=3 -> 0x00000000
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x13, 0x1, 0x34)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BINVI(a=0x00000008,idx=3): expected 0x00000000, got 0x{got:08X}"

    # BINVI: a=0x00000000, idx=3 -> 0x00000008
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x13, 0x1, 0x34)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000008, f"BINVI(a=0x00000000,idx=3): expected 0x00000008, got 0x{got:08X}"

    # BEXTI: funct3=101, funct7=0x24; a=0x00000008, idx=3 -> 0x00000001
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x13, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"BEXTI(a=0x00000008,idx=3): expected 0x00000001, got 0x{got:08X}"

    # BEXTI: a=0x00000000, idx=3 -> 0x00000000
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x13, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BEXTI(a=0x00000000,idx=3): expected 0x00000000, got 0x{got:08X}"

    # ORC.B: funct3=101, funct7=0x14; a=0x00010080 -> 0x00FF00FF
    drive(dut, 0x00010080, 0x00000004, 0x00000000, 0x13, 0x5, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00FF00FF, f"ORC.B(a=0x00010080): expected 0x00FF00FF, got 0x{got:08X}"

    # RORI: funct3=101, funct7=0x30; a=0x00010080, shamt=4 -> 0x00001008
    drive(dut, 0x00010080, 0x00000004, 0x00000000, 0x13, 0x5, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00001008, f"RORI(a=0x00010080,shamt=4): expected 0x00001008, got 0x{got:08X}"

    # REV8: funct3=101, funct7=0x34; a=0x00010080 -> 0x80000100
    drive(dut, 0x00010080, 0x00000004, 0x00000000, 0x13, 0x5, 0x34)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x80000100, f"REV8(a=0x00010080): expected 0x80000100, got 0x{got:08X}"

    # ---- OP (opcode=0x33) ----

    # BSET: funct3=001, funct7=0x14; a=0x00000008, idx=3 -> 0x00000008
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x33, 0x1, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000008, f"BSET(a=0x00000008,idx=3): expected 0x00000008, got 0x{got:08X}"

    # BSET: a=0x00000000, idx=3 -> 0x00000008
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x33, 0x1, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000008, f"BSET(a=0x00000000,idx=3): expected 0x00000008, got 0x{got:08X}"

    # BCLR: funct3=001, funct7=0x24; a=0x00000008, idx=3 -> 0x00000000
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x33, 0x1, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BCLR(a=0x00000008,idx=3): expected 0x00000000, got 0x{got:08X}"

    # BCLR: a=0x00000000, idx=3 -> 0x00000000
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x33, 0x1, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BCLR(a=0x00000000,idx=3): expected 0x00000000, got 0x{got:08X}"

    # BINV: funct3=001, funct7=0x34; a=0x00000008, idx=3 -> 0x00000000
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x33, 0x1, 0x34)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BINV(a=0x00000008,idx=3): expected 0x00000000, got 0x{got:08X}"

    # BINV: a=0x00000000, idx=3 -> 0x00000008
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x33, 0x1, 0x34)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000008, f"BINV(a=0x00000000,idx=3): expected 0x00000008, got 0x{got:08X}"

    # BEXT: funct3=101, funct7=0x24; a=0x00000008, idx=3 -> 0x00000001
    drive(dut, 0x00000008, 0x00000003, 0x00000000, 0x33, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"BEXT(a=0x00000008,idx=3): expected 0x00000001, got 0x{got:08X}"

    # BEXT: a=0x00000000, idx=3 -> 0x00000000
    drive(dut, 0x00000000, 0x00000003, 0x00000000, 0x33, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"BEXT(a=0x00000000,idx=3): expected 0x00000000, got 0x{got:08X}"

    # ROL: funct3=001, funct7=0x30; a=0x80000001, shamt=1 -> 0x00000003
    drive(dut, 0x80000001, 0x00000001, 0x00000000, 0x33, 0x1, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000003, f"ROL(a=0x80000001,shamt=1): expected 0x00000003, got 0x{got:08X}"

    # ROR: funct3=101, funct7=0x30; a=0x80000001, shamt=1 -> 0xC0000000
    drive(dut, 0x80000001, 0x00000001, 0x00000000, 0x33, 0x5, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0xC0000000, f"ROR(a=0x80000001,shamt=1): expected 0xC0000000, got 0x{got:08X}"


@cocotb.test()
async def test_zbs_index_boundary(dut):
    """Edge case: Zbs index boundary -- bit 0 and bit 31 (1<<31 = 0x80000000)."""

    # BSETI idx=31, a=0x00000000 -> 0x80000000
    drive(dut, 0x00000000, 0x0000001F, 0x00000000, 0x13, 0x1, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x80000000, f"BSETI(idx=31,a=0x00000000): expected 0x80000000, got 0x{got:08X}"

    # BEXTI idx=31, a=0x80000000 -> 0x00000001
    drive(dut, 0x80000000, 0x0000001F, 0x00000000, 0x13, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"BEXTI(idx=31,a=0x80000000): expected 0x00000001, got 0x{got:08X}"

    # BSET idx=31, a=0x00000000 -> 0x80000000
    drive(dut, 0x00000000, 0x0000001F, 0x00000000, 0x33, 0x1, 0x14)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x80000000, f"BSET(idx=31,a=0x00000000): expected 0x80000000, got 0x{got:08X}"

    # BEXT idx=31, a=0x80000000 -> 0x00000001
    drive(dut, 0x80000000, 0x0000001F, 0x00000000, 0x33, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"BEXT(idx=31,a=0x80000000): expected 0x00000001, got 0x{got:08X}"

    # BCLRI idx=0, a=0xFFFFFFFF -> 0xFFFFFFFE
    drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x13, 0x1, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0xFFFFFFFE, f"BCLRI(idx=0,a=0xFFFFFFFF): expected 0xFFFFFFFE, got 0x{got:08X}"

    # BEXTI idx=0, a=0x00000001 -> 0x00000001
    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x13, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"BEXTI(idx=0,a=0x00000001): expected 0x00000001, got 0x{got:08X}"

    # BCLR idx=0, a=0xFFFFFFFF -> 0xFFFFFFFE
    drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x33, 0x1, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0xFFFFFFFE, f"BCLR(idx=0,a=0xFFFFFFFF): expected 0xFFFFFFFE, got 0x{got:08X}"

    # BEXT idx=0, a=0x00000001 -> 0x00000001
    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x33, 0x5, 0x24)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"BEXT(idx=0,a=0x00000001): expected 0x00000001, got 0x{got:08X}"


@cocotb.test()
async def test_rotation_zero_amount(dut):
    """Edge case: ROL/ROR/RORI with rotation amount 0 must return operand unchanged
    (no 32-0 shift occurs)."""

    # ROL shamt=0, a=0xDEADBEEF -> 0xDEADBEEF
    drive(dut, 0xDEADBEEF, 0x00000000, 0x00000000, 0x33, 0x1, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0xDEADBEEF, f"ROL(shamt=0,a=0xDEADBEEF): expected 0xDEADBEEF, got 0x{got:08X}"

    # ROR shamt=0, a=0xDEADBEEF -> 0xDEADBEEF
    drive(dut, 0xDEADBEEF, 0x00000000, 0x00000000, 0x33, 0x5, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0xDEADBEEF, f"ROR(shamt=0,a=0xDEADBEEF): expected 0xDEADBEEF, got 0x{got:08X}"

    # RORI shamt=0, a=0x12345678 -> 0x12345678
    drive(dut, 0x12345678, 0x00000000, 0x00000000, 0x13, 0x5, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x12345678, f"RORI(shamt=0,a=0x12345678): expected 0x12345678, got 0x{got:08X}"

    # ROL shamt=0, a=0x80000001 -> 0x80000001 (bits at both extremes)
    drive(dut, 0x80000001, 0x00000000, 0x00000000, 0x33, 0x1, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x80000001, f"ROL(shamt=0,a=0x80000001): expected 0x80000001, got 0x{got:08X}"

    # ROR shamt=0, a=0x00000001 -> 0x00000001
    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x33, 0x5, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000001, f"ROR(shamt=0,a=0x00000001): expected 0x00000001, got 0x{got:08X}"

    # RORI shamt=0, a=0x00000000 -> 0x00000000
    drive(dut, 0x00000000, 0x00000000, 0x00000000, 0x13, 0x5, 0x30)
    await Timer(1, unit="ns")
    got = int(dut.result.value)
    assert got == 0x00000000, f"RORI(shamt=0,a=0x00000000): expected 0x00000000, got 0x{got:08X}"


@cocotb.test()
async def test_zbs_joint_decode_separation(dut):
    """Edge case: instructions sharing funct7 but differing in funct3, or sharing
    funct3 but differing in funct7, must produce distinct results proving the
    joint decode is functional (not collapsed by a dead comparison)."""

    # --- Same funct7=0x24, different funct3: BCLR(001) vs BEXT(101) ---
    # Use a=0xFFFFFFFF, b=0x00000000 (idx=0)
    # BCLR clears bit 0 -> 0xFFFFFFFE
    drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x33, 0x1, 0x24)
    await Timer(1, unit="ns")
    got_bclr = int(dut.result.value)
    assert got_bclr == 0xFFFFFFFE, f"BCLR(funct3=001,funct7=0x24): expected 0xFFFFFFFE, got 0x{got_bclr:08X}"

    # BEXT extracts bit 0 -> 0x00000001
    drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x33, 0x5, 0x24)
    await Timer(1, unit="ns")
    got_bext = int(dut.result.value)
    assert got_bext == 0x00000001, f"BEXT(funct3=101,funct7=0x24): expected 0x00000001, got 0x{got_bext:08X}"

    assert got_bclr != got_bext, \
        f"BCLR and BEXT must differ with same funct7=0x24: BCLR=0x{got_bclr:08X}, BEXT=0x{got_bext:08X}"

    # --- Same funct3=001, different funct7: BSET(0x14) vs BINV(0x34) ---
    # Use a=0x00000001, b=0x00000000 (idx=0, a[0]=1)
    # BSET sets bit 0 (already 1) -> 0x00000001
    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x33, 0x1, 0x14)
    await Timer(1, unit="ns")
    got_bset = int(dut.result.value)
    assert got_bset == 0x00000001, f"BSET(funct3=001,funct7=0x14): expected 0x00000001, got 0x{got_bset:08X}"

    # BINV flips bit 0 (1->0) -> 0x00000000
    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x33, 0x1, 0x34)
    await Timer(1, unit="ns")
    got_binv = int(dut.result.value)
    assert got_binv == 0x00000000, f"BINV(funct3=001,funct7=0x34): expected 0x00000000, got 0x{got_binv:08X}"

    assert got_bset != got_binv, \
        f"BSET and BINV must differ with same funct3=001: BSET=0x{got_bset:08X}, BINV=0x{got_binv:08X}"

    # --- OP-IMM: BCLRI(001/0x24) vs BEXTI(101/0x24) same funct7 ---
    # a=0xFFFFFFFF, b=0x00000000
    drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x13, 0x1, 0x24)
    await Timer(1, unit="ns")
    got_bclri = int(dut.result.value)
    assert got_bclri == 0xFFFFFFFE, f"BCLRI(funct3=001,funct7=0x24): expected 0xFFFFFFFE, got 0x{got_bclri:08X}"

    drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x13, 0x5, 0x24)
    await Timer(1, unit="ns")
    got_bexti = int(dut.result.value)
    assert got_bexti == 0x00000001, f"BEXTI(funct3=101,funct7=0x24): expected 0x00000001, got 0x{got_bexti:08X}"

    assert got_bclri != got_bexti, \
        f"BCLRI and BEXTI must differ with same funct7=0x24: BCLRI=0x{got_bclri:08X}, BEXTI=0x{got_bexti:08X}"

    # --- OP-IMM: BSETI(001/0x14) vs BINVI(001/0x34) same funct3 ---
    # a=0x00000001, b=0x00000000
    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x13, 0x1, 0x14)
    await Timer(1, unit="ns")
    got_bseti = int(dut.result.value)
    assert got_bseti == 0x00000001, f"BSETI(funct3=001,funct7=0x14): expected 0x00000001, got 0x{got_bseti:08X}"

    drive(dut, 0x00000001, 0x00000000, 0x00000000, 0x13, 0x1, 0x34)
    await Timer(1, unit="ns")
    got_binvi = int(dut.result.value)
    assert got_binvi == 0x00000000, f"BINVI(funct3=001,funct7=0x34): expected 0x00000000, got 0x{got_binvi:08X}"

    assert got_bseti != got_binvi, \
        f"BSETI and BINVI must differ with same funct3=001: BSETI=0x{got_bseti:08X}, BINVI=0x{got_binvi:08X}"

    # --- OP-IMM: BEXTI(101/0x24) vs RORI(101/0x30) same funct3 ---
    # a=0x0000000F, b=0x00000003
    # BEXTI extracts bit 3 -> 0x00000001
    drive(dut, 0x0000000F, 0x00000003, 0x00000000, 0x13, 0x5, 0x24)
    await Timer(1, unit="ns")
    got_bexti2 = int(dut.result.value)
    assert got_bexti2 == 0x00000001, f"BEXTI(a=0x0000000F,idx=3): expected 0x00000001, got 0x{got_bexti2:08X}"

    # RORI(a=0x0000000F, shamt=3) = rotate_right(0xF, 3) = 0xE0000001
    drive(dut, 0x0000000F, 0x00000003, 0x00000000, 0x13, 0x5, 0x30)
    await Timer(1, unit="ns")
    got_rori = int(dut.result.value)
    assert got_rori == 0xE0000001, f"RORI(a=0x0000000F,shamt=3): expected 0xE0000001, got 0x{got_rori:08X}"

    assert got_bexti2 != got_rori, \
        f"BEXTI and RORI must differ with same funct3=101: BEXTI=0x{got_bexti2:08X}, RORI=0x{got_rori:08X}"
