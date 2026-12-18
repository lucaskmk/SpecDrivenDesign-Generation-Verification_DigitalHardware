"""Regression module for entity `ctrl` — BRANCH decode (opcode 1100011).

Immutable failure evidence:
  The OP_BRANCH case of src/ctrl.vhd used the wrong funct3 map.  The normative
  RISC-V branch encodings are BEQ=000, BNE=001, BLT=100, BGE=101, BLTU=110,
  BGEU=111, with funct3 010 and 011 reserved (INERT).  The defective decoder
  admitted 010/011 as signed BLT/BGE, declared 110/111 INERT (so BLTU/BGEU
  never set branch_taken), and evaluated the real BLT (100) with unsigned
  semantics.

  The expected values below are taken from that evidence and are never
  relaxed.  `ctrl` is purely combinational and memoryless: each stimulus
  triple is driven on the input ports, a short settling interval elapses, and
  all nine output ports are sampled.  Only DUT ports are used.
"""

import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# Golden helpers
# ---------------------------------------------------------------------------

OP_BRANCH = 0x63  # opcode 1100011

# INERT tuple, ordered as the nine output ports:
# (reg_write, wb_sel, alu_src, imm_sel, pc_src, branch_taken,
#  mem_write, mem_width, load_sel)
INERT = (0, 0x0, 0, 0x0, 0x0, 0, 0, 0x0, 0x0)


def _s32(v):
    """Interpret a 32-bit unsigned Python int as signed 32-bit."""
    return v - 0x100000000 if v >= 0x80000000 else v


def _branch_word(funct3, rs1=1, rs2=2):
    """B-type word, offset #0:
    (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | 0x63.
    Every B-immediate bit is zero for offset #0."""
    return (((rs2 & 0x1F) << 20) | ((rs1 & 0x1F) << 15) |
            ((funct3 & 0x7) << 12) | OP_BRANCH)


def _branch_tuple(taken):
    """Full nine-element tuple of a legal conditional branch."""
    return (
        0,                         # reg_write
        0x0,                       # wb_sel = "00"
        0,                         # alu_src
        0x2,                       # imm_sel = "010"
        0x1 if taken else 0x0,     # pc_src = "01" taken / "00" not taken
        1 if taken else 0,         # branch_taken
        0,                         # mem_write
        0x0,                       # mem_width
        0x0,                       # load_sel
    )


async def _apply(dut, instr, rs1, rs2):
    """Drive every input port and let the combinational logic settle."""
    dut.instr.value = instr
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    await Timer(1, unit="ns")


def _sample(dut):
    """Sample all nine output ports as integers."""
    return (
        int(dut.reg_write.value),
        int(dut.wb_sel.value),
        int(dut.alu_src.value),
        int(dut.imm_sel.value),
        int(dut.pc_src.value),
        int(dut.branch_taken.value),
        int(dut.mem_write.value),
        int(dut.mem_width.value),
        int(dut.load_sel.value),
    )


async def _check_branch(dut, funct3, rs1, rs2, exp_taken):
    """Drive a legal branch word and assert the full nine-element tuple."""
    instr = _branch_word(funct3)
    await _apply(dut, instr, rs1, rs2)
    got = _sample(dut)
    exp = _branch_tuple(exp_taken)
    assert got == exp, (
        f"branch funct3={funct3:03b} instr=0x{instr:08X} "
        f"rs1=0x{rs1:08X} rs2=0x{rs2:08X}: "
        f"expected {exp}, observed {got}"
    )


# ---------------------------------------------------------------------------
# Test 1 — exact failure: branch funct3 map
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_branch_funct3_map_exact_failure(dut):
    """The six legal branch funct3 values must decode as legal branches with
    the correct condition, and reserved funct3 010/011 must be INERT.

    Operand pair (0xFFFFFFFF, 0x00000001) makes the signed and unsigned
    comparators disagree, exposing every part of the defect: BLT must be
    taken (signed -1 < 1) while BLTU must not be taken (unsigned), and
    BLTU/BGEU must be legal (not INERT)."""
    rs1 = 0xFFFFFFFF  # signed -1, unsigned 4294967295
    rs2 = 0x00000001  # signed +1, unsigned 1

    # (funct3, legal_branch, expected_taken) per the failure evidence.
    cases = [
        (0b000, True,  False),  # BEQ : 0xFFFFFFFF != 1       -> not taken
        (0b001, True,  True),   # BNE : 0xFFFFFFFF != 1       -> taken
        (0b010, False, None),   # reserved                     -> INERT
        (0b011, False, None),   # reserved                     -> INERT
        (0b100, True,  True),   # BLT  signed: -1 < 1          -> taken
        (0b101, True,  False),  # BGE  signed: -1 >= 1         -> not taken
        (0b110, True,  False),  # BLTU unsigned: 0xFFFFFFFF<1  -> not taken
        (0b111, True,  True),   # BGEU unsigned: 0xFFFFFFFF>=1 -> taken
    ]

    for funct3, legal, taken in cases:
        instr = _branch_word(funct3)
        await _apply(dut, instr, rs1, rs2)
        got = _sample(dut)
        exp = _branch_tuple(taken) if legal else INERT
        assert got == exp, (
            f"funct3={funct3:03b} instr=0x{instr:08X} "
            f"rs1=0x{rs1:08X} rs2=0x{rs2:08X}: "
            f"expected {exp}, observed {got}"
        )


# ---------------------------------------------------------------------------
# Test 2 — edge case: signed vs unsigned divergence
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_branch_signed_unsigned_divergence(dut):
    """Operand pairs where the signed and unsigned interpretations disagree.
    BLT/BGE must use signed comparison and BLTU/BGEU unsigned; a comparator
    that ignored the sign interpretation fails here."""
    pairs = [
        (0xFFFFFFFF, 0x00000001),  # (-1, +1)
        (0x00000001, 0xFFFFFFFF),  # (+1, -1)
        (0x80000000, 0x7FFFFFFF),  # (-2^31, +2^31-1)
    ]
    for a, b in pairs:
        await _check_branch(dut, 0b100, a, b, _s32(a) < _s32(b))   # BLT signed
        await _check_branch(dut, 0b101, a, b, _s32(a) >= _s32(b))  # BGE signed
        await _check_branch(dut, 0b110, a, b, a < b)               # BLTU unsigned
        await _check_branch(dut, 0b111, a, b, a >= b)              # BGEU unsigned


# ---------------------------------------------------------------------------
# Test 3 — edge case: equality and bit-31 sign boundary
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_branch_equality_and_sign_boundaries(dut):
    """Equal operands and the bit-31 sign boundary.  Only BEQ/BNE react to
    equality; the ordered comparators still produce their result (BGE/BGEU
    taken when equal).  Flipping bit 31 of rs1 with rs2=0 flips BLT but not
    BLTU; with rs2=0x80000000 it flips BLTU/BGEU while BLT/BGE stay stable."""
    # Equal operands.
    for a, b in [(0x80000000, 0x80000000),
                 (0x00000000, 0x00000000),
                 (0x00000001, 0x00000001)]:
        await _check_branch(dut, 0b000, a, b, a == b)            # BEQ taken
        await _check_branch(dut, 0b001, a, b, a != b)            # BNE not taken
        await _check_branch(dut, 0b100, a, b, _s32(a) < _s32(b))   # BLT not taken
        await _check_branch(dut, 0b101, a, b, _s32(a) >= _s32(b))  # BGE taken
        await _check_branch(dut, 0b110, a, b, a < b)              # BLTU not taken
        await _check_branch(dut, 0b111, a, b, a >= b)             # BGEU taken

    # rs2 = 0x00000000: flip bit 31 of rs1 -> BLT flips, BLTU stays not-taken.
    await _check_branch(dut, 0b100, 0x7FFFFFFF, 0x00000000, False)
    await _check_branch(dut, 0b100, 0x80000000, 0x00000000, True)
    await _check_branch(dut, 0b110, 0x7FFFFFFF, 0x00000000, False)
    await _check_branch(dut, 0b110, 0x80000000, 0x00000000, False)

    # rs2 = 0x80000000: flip bit 31 of rs1 -> BLTU/BGEU flip, BLT/BGE stable.
    await _check_branch(dut, 0b110, 0x7FFFFFFF, 0x80000000, True)
    await _check_branch(dut, 0b110, 0x80000000, 0x80000000, False)
    await _check_branch(dut, 0b111, 0x7FFFFFFF, 0x80000000, False)
    await _check_branch(dut, 0b111, 0x80000000, 0x80000000, True)
    await _check_branch(dut, 0b100, 0x7FFFFFFF, 0x80000000, False)
    await _check_branch(dut, 0b100, 0x80000000, 0x80000000, False)
    await _check_branch(dut, 0b101, 0x7FFFFFFF, 0x80000000, True)
    await _check_branch(dut, 0b101, 0x80000000, 0x80000000, True)


# ---------------------------------------------------------------------------
# Test 4 — edge case: pc_src coupling and reserved-funct3 INERT tuple
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_branch_pc_src_coupling_and_reserved_inert(dut):
    """(a) pc_src must be "01" exactly when branch_taken='1' for every legal
    branch; (b) reserved funct3 010/011 must produce the full INERT tuple,
    independent of the operand ports."""
    pairs = [
        (0x00000005, 0x0000000A),
        (0x0000000A, 0x00000005),
        (0x00000007, 0x00000007),
        (0xFFFFFFFF, 0x00000001),
    ]
    for a, b in pairs:
        await _check_branch(dut, 0b000, a, b, a == b)
        await _check_branch(dut, 0b001, a, b, a != b)
        await _check_branch(dut, 0b100, a, b, _s32(a) < _s32(b))
        await _check_branch(dut, 0b101, a, b, _s32(a) >= _s32(b))
        await _check_branch(dut, 0b110, a, b, a < b)
        await _check_branch(dut, 0b111, a, b, a >= b)

    # Reserved funct3 -> full INERT tuple across several operand pairs.
    inert_pairs = [
        (0x00000000, 0x00000000),
        (0x00000000, 0xFFFFFFFF),
        (0xFFFFFFFF, 0x80000000),
    ]
    for funct3 in (0b010, 0b011):
        instr = _branch_word(funct3)
        for a, b in inert_pairs:
            await _apply(dut, instr, a, b)
            got = _sample(dut)
            assert got == INERT, (
                f"reserved funct3={funct3:03b} instr=0x{instr:08X} "
                f"rs1=0x{a:08X} rs2=0x{b:08X}: "
                f"expected INERT {INERT}, observed {got}"
            )
