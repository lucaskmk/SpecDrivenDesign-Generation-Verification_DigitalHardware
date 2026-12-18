"""Cocotb module for entity ``immediate_generator``.

Focal behavior: ``imm_s`` is the sign-extended concatenation
``instr(31 downto 25) || instr(11 downto 7)``, i.e. the low five immediate bits
come from ``instr(11 downto 7)``, the next seven from ``instr(31 downto 25)``,
and the assembled bit 11 (which is ``instr(31)``) is copied into
``imm_s(31 downto 12)``.

The component is purely combinational and defines an output for every binary
32-bit ``instr`` value, regardless of opcode validity. The S-type source fields
are therefore exercised by driving raw bit patterns on the public ``instr``
port and observing the public ``imm_s`` port after combinational propagation.
"""

import cocotb
from cocotb.triggers import Timer

WORD_MASK = 0xFFFFFFFF
PROPAGATION_DELAY_NS = 1


def _set_bits(word, high, low, value):
    """Return ``word`` with bits ``high downto low`` replaced by ``value``."""
    width = high - low + 1
    field_mask = ((1 << width) - 1) << low
    return ((word & WORD_MASK) & ~field_mask) | (
        (value & ((1 << width) - 1)) << low
    )


def make_s_source_fields(upper7, lower5, base=0x00000000):
    """Build a word whose S-type source fields hold the given patterns.

    ``upper7`` lands in ``instr(31 downto 25)`` (immediate bits 11 downto 5)
    and ``lower5`` lands in ``instr(11 downto 7)`` (immediate bits 4 downto 0).
    """
    word = _set_bits(base, 31, 25, upper7)
    return _set_bits(word, 11, 7, lower5)


def imm_s_reference(instr):
    """Independent reference: imm_s = sext(instr(31 downto 25) || instr(11 downto 7))."""
    assembled = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    assembled &= 0xFFF
    if assembled & 0x800:
        assembled |= 0xFFFFF000
    return assembled & WORD_MASK


async def _check_imm_s(dut, instr, context):
    """Drive ``instr``, wait for combinational settling and check ``imm_s``."""
    instr &= WORD_MASK
    dut.instr.value = instr
    await Timer(PROPAGATION_DELAY_NS, unit="ns")
    observed = int(dut.imm_s.value) & WORD_MASK
    expected = imm_s_reference(instr)
    assert observed == expected, (
        f"{context}: instr=0x{instr:08X}, imm_s expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
    return observed


@cocotb.test()
async def test_imm_s_field_extraction_and_sign_extension(dut):
    """Check S immediate field routing and sign extension through the public ports."""

    # --- Nominal vectors: distinct, non-identical patterns in both S fields. ---
    distinct_vectors = (
        (make_s_source_fields(0x55, 0x0A), "distinct fields 0x55 / 0x0A"),
        (make_s_source_fields(0x2A, 0x15), "distinct fields 0x2A / 0x15"),
        (make_s_source_fields(0x40, 0x1F), "assembled bit 11 set"),
        (make_s_source_fields(0x7F, 0x1F), "all S source bits set"),
    )
    for instr, context in distinct_vectors:
        await _check_imm_s(dut, instr, context)

    # --- Assembled 12-bit values, including the sign boundary 0x800. ---
    boundary_vectors = (
        (0x000, "assembled immediate 0x000"),
        (0x001, "assembled immediate 0x001"),
        (0x7FF, "assembled immediate 0x7FF"),
        (0x800, "assembled immediate 0x800"),
        (0xFFF, "assembled immediate 0xFFF"),
    )
    for assembled, context in boundary_vectors:
        upper7 = (assembled >> 5) & 0x7F
        lower5 = assembled & 0x1F
        await _check_imm_s(dut, make_s_source_fields(upper7, lower5), context)

    # --- Toggle every S source bit individually from a fixed baseline. ---
    baseline = make_s_source_fields(0x15, 0x0A)
    source_bits = list(range(25, 32)) + list(range(7, 12))
    for bit in source_bits:
        await _check_imm_s(
            dut, baseline ^ (1 << bit), f"toggled S source bit instr({bit})"
        )

    # --- Toggling any non-source bit alone leaves imm_s unchanged. ---
    baseline_imm_s = await _check_imm_s(dut, baseline, "fixed baseline")
    non_source_bits = list(range(12, 25)) + list(range(0, 7))
    for bit in non_source_bits:
        observed = await _check_imm_s(
            dut, baseline ^ (1 << bit), f"toggled non-source bit instr({bit})"
        )
        assert observed == baseline_imm_s, (
            f"toggled non-source bit instr({bit}): imm_s expected "
            f"0x{baseline_imm_s:08X}, observed 0x{observed:08X}"
        )
