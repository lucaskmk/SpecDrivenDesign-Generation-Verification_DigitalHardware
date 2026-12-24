"""Regression tests for the decompressor build failure (run 05).

Failure evidence: `ghdl -m --std=08 decompressor` failed with
`no function declarations for operator "&"` at decompressor.vhd lines
97 (IMM6), 101 (C.ADDI16SP), 102 (C.LUI), 105 (C.J / C.JAL) and
108 (C.BEQZ / C.BNEZ). These tests run only if the design builds, and they
check the outputs produced by each of those five immediate paths.
"""

import cocotb
from cocotb.triggers import Timer

# Immediate maps: (source bit in the halfword, destination immediate bit).
IMM6_MAP = ((12, 5), (6, 4), (5, 3), (4, 2), (3, 1), (2, 0))
I16SP_MAP = ((12, 9), (6, 4), (5, 6), (4, 8), (3, 7), (2, 5))
ILUI_MAP = ((12, 17), (6, 16), (5, 15), (4, 14), (3, 13), (2, 12))
IJ_MAP = ((12, 11), (11, 4), (10, 9), (9, 8), (8, 10), (7, 6),
          (6, 7), (5, 3), (4, 2), (3, 1), (2, 5))
IB_MAP = ((12, 8), (11, 4), (10, 3), (6, 7), (5, 6), (4, 2), (3, 1), (2, 5))

UPPER_HALVES = (0x0000, 0xFFFF, 0xA5A5, 0x5A5A)


def enc_i(imm, rs1, funct3, rd, opcode=0x13):
    return (((imm & 0xFFF) << 20) | (rs1 << 15) | (funct3 << 12)
            | (rd << 7) | opcode)


def enc_u(imm, rd):
    return (imm & 0xFFFFF000) | (rd << 7) | 0x37


def enc_j(imm, rd):
    return ((((imm >> 20) & 0x1) << 31) | (((imm >> 1) & 0x3FF) << 21)
            | (((imm >> 11) & 0x1) << 20) | (((imm >> 12) & 0xFF) << 12)
            | (rd << 7) | 0x6F)


def enc_b(imm, rs1, funct3):
    return ((((imm >> 12) & 0x1) << 31) | (((imm >> 5) & 0x3F) << 25)
            | (rs1 << 15) | (funct3 << 12) | (((imm >> 1) & 0xF) << 8)
            | (((imm >> 11) & 0x1) << 7) | 0x63)


def immediates(imm_map):
    """Yield (halfword immediate bits, signed value) for every combination."""
    sign_bit = max(dst for _, dst in imm_map)
    for pattern in range(1 << len(imm_map)):
        ci_bits = 0
        value = 0
        for index, (src, dst) in enumerate(imm_map):
            if (pattern >> index) & 0x1:
                ci_bits |= 1 << src
                value |= 1 << dst
        if value & (1 << sign_bit):
            value -= 1 << (sign_bit + 1)
        yield ci_bits, value


async def check(dut, raw, expected, illegal=0, compressed=1):
    dut.raw.value = raw
    await Timer(1, unit="ns")
    observed = (int(dut.instr_out.value), int(dut.is_compressed.value),
                int(dut.illegal.value))
    assert observed == (expected, compressed, illegal), (
        f"raw=0x{raw:08X}: expected instr_out=0x{expected:08X} "
        f"is_compressed={compressed} illegal={illegal}, observed "
        f"instr_out=0x{observed[0]:08X} is_compressed={observed[1]} "
        f"illegal={observed[2]}"
    )


@cocotb.test()
async def test_failing_immediate_expressions_golden_vectors(dut):
    """Exact evidence: every construct that failed to compile must work."""
    vectors = (
        # IMM6 (line 97)
        (0x0505, 0x00150513), (0x157D, 0xFFF50513),
        (0x52FD, 0xFFF00293), (0x987D, 0xFFF47413),
        # C.ADDI16SP (line 101)
        (0x6105, 0x02010113), (0x717D, 0xFF010113),
        # C.LUI (line 102)
        (0x6505, 0x00001537), (0x757D, 0xFFFFF537),
        # C.J and C.JAL (line 105)
        (0xA001, 0x0000006F), (0xBFFD, 0xFFFFF06F), (0x2001, 0x000000EF),
        # C.BEQZ and C.BNEZ (line 108)
        (0xC001, 0x00040063), (0xDC7D, 0xFE040FE3), (0xE001, 0x00041063),
    )
    for halfword, expected in vectors:
        for upper in UPPER_HALVES:
            await check(dut, (upper << 16) | halfword, expected)


@cocotb.test()
async def test_imm6_all_values(dut):
    """C.ADDI, C.LI and C.ANDI across every 6-bit signed immediate."""
    for bits, imm in immediates(IMM6_MAP):
        await check(dut, 0x0501 | bits, enc_i(imm, 10, 0x0, 10))
        await check(dut, 0x4281 | bits, enc_i(imm, 0, 0x0, 5))
        await check(dut, 0x8801 | bits, enc_i(imm, 8, 0x7, 8))


@cocotb.test()
async def test_addi16sp_and_lui_all_values(dut):
    """Every immediate, including the zero value that is reserved."""
    for bits, imm in immediates(I16SP_MAP):
        if imm == 0:
            await check(dut, 0x6101 | bits, 0x00000000, illegal=1)
        else:
            await check(dut, 0x6101 | bits, enc_i(imm, 2, 0x0, 2))

    for bits, imm in immediates(ILUI_MAP):
        for rd in (0, 10, 31):
            halfword = 0x6001 | (rd << 7) | bits
            if imm == 0:
                await check(dut, halfword, 0x00000000, illegal=1)
            else:
                await check(dut, halfword, enc_u(imm, rd))


@cocotb.test()
async def test_jump_offsets_all_values(dut):
    """C.J links to x0 and C.JAL to x1, for every 12-bit offset."""
    for bits, imm in immediates(IJ_MAP):
        await check(dut, 0xA001 | bits, enc_j(imm, 0))
        await check(dut, 0x2001 | bits, enc_j(imm, 1))


@cocotb.test()
async def test_branch_offsets_all_values(dut):
    """C.BEQZ and C.BNEZ for every 9-bit offset and two base registers."""
    for bits, imm in immediates(IB_MAP):
        for field in (0, 7):
            await check(dut, 0xC001 | (field << 7) | bits,
                        enc_b(imm, 8 + field, 0x0))
            await check(dut, 0xE001 | (field << 7) | bits,
                        enc_b(imm, 8 + field, 0x1))


@cocotb.test()
async def test_32bit_words_bypass_immediate_expansion(dut):
    """Words with both low bits set pass through, even with busy upper bits."""
    words = (0x00000003, 0xFFFFFFFF, 0x00000013, 0x00100073,
             0xA5A5A5A7, 0x5A5A5A5B, 0x0000757F, 0x0000BFFF)
    for word in words:
        await check(dut, word, word, compressed=0)
