import cocotb
from cocotb.triggers import Timer


REFERENCE_WORD_A = 0x8A7B9C5D

WIDTH_BYTE = 0x0
WIDTH_HALF = 0x1

LANE_LOW = 0x0
ZERO_EXTEND = 1

SETTLE_NS = 1


def reference_load(word, addr_low, mem_width, load_unsigned):
    """Reference model written directly from the contract selection tables."""
    if mem_width == 0x0:
        shift = 8 * (addr_low & 0x3)
        piece = (word >> shift) & 0xFF
        if load_unsigned == 0 and (piece & 0x80):
            piece |= 0xFFFFFF00
        return piece & 0xFFFFFFFF
    if mem_width == 0x1:
        shift = 16 * ((addr_low >> 1) & 0x1)
        piece = (word >> shift) & 0xFFFF
        if load_unsigned == 0 and (piece & 0x8000):
            piece |= 0xFFFF0000
        return piece & 0xFFFFFFFF
    return word & 0xFFFFFFFF


@cocotb.test()
async def test_load_unit_halfword_low_lane_zero_extended(dut):
    """LHU on the low lane of word A yields 0x00009C5D (16-bit slice, zero-extended)."""
    # The entity is purely combinational: there is no clk and no rst port.
    # Drive every input to a known value before the first sample.

    # ------------------------------------------------------------------
    # Support sample (baseline, already witnessed elsewhere): byte width,
    # lane offset zero, zero extension, reference word A.
    # ------------------------------------------------------------------
    dut.data_read_data.value = REFERENCE_WORD_A
    dut.addr_low.value = LANE_LOW
    dut.mem_width.value = WIDTH_BYTE
    dut.load_unsigned.value = ZERO_EXTEND
    await Timer(SETTLE_NS, unit="ns")

    baseline_expected = 0x0000005D
    assert baseline_expected == reference_load(
        REFERENCE_WORD_A, LANE_LOW, WIDTH_BYTE, ZERO_EXTEND
    ), "internal testbench error: baseline constant disagrees with the reference model"

    baseline_observed = int(dut.load_data.value)
    assert baseline_observed == baseline_expected, (
        f"baseline load_data mismatch for data_read_data=0x{REFERENCE_WORD_A:08X}, "
        f"addr_low=0x{LANE_LOW:X}, mem_width=0x{WIDTH_BYTE:X}, "
        f"load_unsigned={ZERO_EXTEND}: expected 0x{baseline_expected:08X}, "
        f"observed 0x{baseline_observed:08X}"
    )

    # ------------------------------------------------------------------
    # Focal sample: change only mem_width to the halfword encoding.
    # data_read_data, addr_low and load_unsigned are left untouched.
    # ------------------------------------------------------------------
    dut.mem_width.value = WIDTH_HALF
    await Timer(SETTLE_NS, unit="ns")

    # The untouched inputs must still carry the baseline values.
    held_word = int(dut.data_read_data.value)
    held_lane = int(dut.addr_low.value)
    held_mode = int(dut.load_unsigned.value)
    held_width = int(dut.mem_width.value)
    assert held_word == REFERENCE_WORD_A, (
        f"data_read_data changed between samples: expected 0x{REFERENCE_WORD_A:08X}, "
        f"observed 0x{held_word:08X}"
    )
    assert held_lane == LANE_LOW, (
        f"addr_low changed between samples: expected 0x{LANE_LOW:X}, "
        f"observed 0x{held_lane:X}"
    )
    assert held_mode == ZERO_EXTEND, (
        f"load_unsigned changed between samples: expected {ZERO_EXTEND}, "
        f"observed {held_mode}"
    )
    assert held_width == WIDTH_HALF, (
        f"mem_width not at halfword encoding: expected 0x{WIDTH_HALF:X}, "
        f"observed 0x{held_width:X}"
    )

    focal_expected = 0x00009C5D  # T2 table: word A, addr_low 00, load_unsigned = '1'
    assert focal_expected == reference_load(
        REFERENCE_WORD_A, LANE_LOW, WIDTH_HALF, ZERO_EXTEND
    ), "internal testbench error: focal constant disagrees with the reference model"

    focal_observed = int(dut.load_data.value)

    # Main expectation: full 32-bit comparison against the T2 table value.
    assert focal_observed == focal_expected, (
        f"halfword load_data mismatch for data_read_data=0x{REFERENCE_WORD_A:08X}, "
        f"addr_low=0x{LANE_LOW:X}, mem_width=0x{WIDTH_HALF:X}, "
        f"load_unsigned={ZERO_EXTEND}: expected 0x{focal_expected:08X}, "
        f"observed 0x{focal_observed:08X}"
    )

    # Upper halfword is zero and lower halfword is the low 16 bits of the word.
    upper_observed = (focal_observed >> 16) & 0xFFFF
    lower_observed = focal_observed & 0xFFFF
    lower_expected = REFERENCE_WORD_A & 0xFFFF
    assert upper_observed == 0x0000, (
        f"load_data bits 31:16 not zero under zero extension: expected 0x0000, "
        f"observed 0x{upper_observed:04X} (load_data=0x{focal_observed:08X})"
    )
    assert lower_observed == lower_expected, (
        f"load_data bits 15:0 are not the low halfword of data_read_data: "
        f"expected 0x{lower_expected:04X}, observed 0x{lower_observed:04X} "
        f"(load_data=0x{focal_observed:08X})"
    )

    # The halfword result differs from the byte baseline only in bits 15:8.
    difference = focal_observed ^ baseline_observed
    assert difference != 0x00000000, (
        f"halfword encoding produced the byte-width result: baseline "
        f"0x{baseline_observed:08X}, observed 0x{focal_observed:08X}"
    )
    difference_expected = 0x00009C00
    assert difference == difference_expected, (
        f"byte-to-halfword difference mismatch: expected 0x{difference_expected:08X} "
        f"(confined to bits 15:8), observed 0x{difference:08X}"
    )
    assert (difference & 0xFFFF00FF) == 0x00000000, (
        f"byte-to-halfword difference leaks outside bits 15:8: expected 0x00000000, "
        f"observed 0x{difference & 0xFFFF00FF:08X}"
    )

    # The halfword encoding must not behave as word pass-through.
    assert focal_observed != REFERENCE_WORD_A, (
        f"halfword encoding behaved as word pass-through: expected "
        f"0x{focal_expected:08X}, observed 0x{focal_observed:08X}"
    )
