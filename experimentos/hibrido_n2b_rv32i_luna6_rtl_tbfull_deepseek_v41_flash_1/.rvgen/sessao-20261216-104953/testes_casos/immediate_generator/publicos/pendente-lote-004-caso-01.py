"""Cocotb test for the B-immediate routing and sign extension of `immediate_generator`.

The test drives the public `instr` port with legal RV32I branch instructions
and observes the public `imm_b` port after combinational settling.  Expected
values come from an independent software reference of the immediate formulas.

The external `rvgen` assembler is used when it is importable; otherwise a
self-contained encoder for the single `beq` instruction under test is used so
that the test never depends on an unavailable package.
"""

import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.assembler import assemble_rv32i
except ImportError:  # pragma: no cover - alternate package layout
    try:
        from rvgen import assemble_rv32i
    except ImportError:  # pragma: no cover - no assembler available
        assemble_rv32i = None


def _sext(value, bits):
    """Sign-extend `value`, which holds `bits` bits, to 32 bits."""
    value &= (1 << bits) - 1
    if value & (1 << (bits - 1)):
        value -= (1 << bits)
    return value & 0xFFFFFFFF


def _reference_immediates(instr):
    """Independent software reference for all five immediates."""
    imm_i = _sext((instr >> 20) & 0xFFF, 12)
    imm_s = _sext((((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F), 12)
    imm_b = _sext(
        (((instr >> 31) & 0x1) << 12)
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1),
        13,
    )
    imm_u = instr & 0xFFFFF000
    imm_j = _sext(
        (((instr >> 31) & 0x1) << 20)
        | (((instr >> 12) & 0xFF) << 12)
        | (((instr >> 20) & 0x1) << 11)
        | (((instr >> 21) & 0x3FF) << 1),
        21,
    )
    return imm_i, imm_s, imm_b, imm_u, imm_j


def _encode_beq(rs1, rs2, offset):
    """Encode a legal RV32I `beq rs1, rs2, offset` instruction word."""
    assert offset % 2 == 0, "branch offsets must be even"
    imm = offset & 0x1FFF
    word = 0x63
    word |= ((imm >> 1) & 0xF) << 8
    word |= (rs1 & 0x1F) << 15
    word |= (rs2 & 0x1F) << 20
    word |= ((imm >> 5) & 0x3F) << 25
    word |= ((imm >> 11) & 0x1) << 7
    word |= ((imm >> 12) & 0x1) << 31
    return word & 0xFFFFFFFF


def _assemble_words(source):
    """Assemble `source` and normalise the result to a list of 32-bit ints."""
    result = assemble_rv32i(source)
    if isinstance(result, int):
        return [result & 0xFFFFFFFF]
    if isinstance(result, dict):
        return [int(result[key]) & 0xFFFFFFFF for key in sorted(result)]
    if isinstance(result, (bytes, bytearray)):
        data = bytes(result)
        return [
            int.from_bytes(data[i:i + 4], "little")
            for i in range(0, len(data) - 3, 4)
        ]
    return [int(word) & 0xFFFFFFFF for word in result]


def _branch_program(offset_bytes):
    """Assembly text holding one `beq` whose target is `offset_bytes` away."""
    assert offset_bytes % 4 == 0, "branch offsets must be word aligned"
    steps = offset_bytes // 4
    filler = "addi x0, x0, 0"
    if steps == 0:
        return "start:\nbeq x1, x2, start\n"
    if steps > 0:
        lines = ["start:", "beq x1, x2, target"]
        lines.extend([filler] * (steps - 1))
        lines.append("target:")
        return "\n".join(lines) + "\n"
    lines = ["target:"]
    lines.extend([filler] * (-steps - 1))
    lines.append("start:")
    lines.append("beq x1, x2, target")
    return "\n".join(lines) + "\n"


def _branch_words(offset_bytes):
    """Return the assembled words for a program holding one `beq`."""
    assert offset_bytes % 4 == 0, "branch offsets must be word aligned"
    if assemble_rv32i is not None:
        return _assemble_words(_branch_program(offset_bytes))
    return [_encode_beq(1, 2, offset_bytes)]


@cocotb.test()
async def test_imm_b_routing_and_sign_extension(dut):
    """B immediate: scattered source fields, fixed zero LSB, sign extension."""
    offsets = [0, 4, 8, 2048, 4092, -4, -8, -2048, -4096]

    for offset in offsets:
        words = _branch_words(offset)

        branch = None
        for word in words:
            if (word & 0x7F) == 0x63:
                branch = word
                break
        assert branch is not None, (
            f"no branch instruction assembled for offset {offset}"
        )

        dut.instr.value = branch
        await Timer(1, unit="ns")

        exp_i, exp_s, exp_b, exp_u, exp_j = _reference_immediates(branch)

        obs_b = int(dut.imm_b.value)
        assert obs_b == exp_b, (
            f"imm_b for instr 0x{branch:08X} (offset {offset}): "
            f"expected 0x{exp_b:08X}, observed 0x{obs_b:08X}"
        )
        assert (obs_b & 0x1) == 0, (
            f"imm_b(0) must be zero for instr 0x{branch:08X}, "
            f"observed 0x{obs_b:08X}"
        )

        obs_i = int(dut.imm_i.value)
        assert obs_i == exp_i, (
            f"imm_i for instr 0x{branch:08X}: "
            f"expected 0x{exp_i:08X}, observed 0x{obs_i:08X}"
        )
        obs_s = int(dut.imm_s.value)
        assert obs_s == exp_s, (
            f"imm_s for instr 0x{branch:08X}: "
            f"expected 0x{exp_s:08X}, observed 0x{obs_s:08X}"
        )
        obs_u = int(dut.imm_u.value)
        assert obs_u == exp_u, (
            f"imm_u for instr 0x{branch:08X}: "
            f"expected 0x{exp_u:08X}, observed 0x{obs_u:08X}"
        )
        obs_j = int(dut.imm_j.value)
        assert obs_j == exp_j, (
            f"imm_j for instr 0x{branch:08X}: "
            f"expected 0x{exp_j:08X}, observed 0x{obs_j:08X}"
        )

    # Explicit sign-boundary witnesses for the 13-bit B immediate: the largest
    # positive offset stays positive, while -4096 encodes as 0x1000 and must
    # sign-extend into every bit above the assembled bit 12.
    for offset, expected in ((4092, 0x00000FFC), (-4096, 0xFFFFF000)):
        words = _branch_words(offset)
        branch = None
        for word in words:
            if (word & 0x7F) == 0x63:
                branch = word
                break
        assert branch is not None, (
            f"no branch instruction assembled for offset {offset}"
        )
        dut.instr.value = branch
        await Timer(1, unit="ns")
        observed = int(dut.imm_b.value)
        assert observed == expected, (
            f"imm_b sign boundary at offset {offset} for instr "
            f"0x{branch:08X}: expected 0x{expected:08X}, "
            f"observed 0x{observed:08X}"
        )
