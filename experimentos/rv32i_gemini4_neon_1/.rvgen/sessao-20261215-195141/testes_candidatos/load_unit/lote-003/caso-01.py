import cocotb
from cocotb.triggers import Timer

FUNCT3_LH = 0x1
FUNCT3_LHU = 0x5

OFFSET_LOW_HALF = 0x0
OFFSET_HIGH_HALF = 0x2


async def _settle_and_assert(dut, expected, context):
    """Wait for combinational propagation and check load_data against expected."""
    await Timer(1, unit="ns")
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"{context}: expected load_data=0x{expected:08X}, "
        f"observed load_data=0x{observed:08X} "
        f"(mem_data=0x{int(dut.mem_data.value):08X}, "
        f"addr_offset=0x{int(dut.addr_offset.value):X}, "
        f"funct3=0x{int(dut.funct3.value):X})"
    )


@cocotb.test()
async def test_load_unit_aligned_halfword_lh_lhu(dut):
    """Verify aligned LH/LHU lane extraction, bit-15 extension, boundaries, and isolation."""
    # Initialize all input ports to known valid values before the first observation.
    dut.mem_data.value = 0x8A757B84
    dut.addr_offset.value = OFFSET_LOW_HALF
    dut.funct3.value = FUNCT3_LH
    await _settle_and_assert(dut, 0x00007B84, "Initial LH lower halfword on 0x8A757B84")

    # 1. Aligned lane selection with distinct bytes and bit-7 opposite to bit-15 in each halfword:
    #    Word 0x8A757B84: low 0x7B84 (bit 15 = 0, bit 7 = 1), high 0x8A75 (bit 15 = 1, bit 7 = 0).
    #    Word 0x3C92D41E: low 0xD41E (bit 15 = 1, bit 7 = 0), high 0x3C92 (bit 15 = 0, bit 7 = 1).
    lane_cases = (
        (0x8A757B84, FUNCT3_LH, OFFSET_LOW_HALF, 0x00007B84, OFFSET_HIGH_HALF, 0xFFFF8A75),
        (0x8A757B84, FUNCT3_LHU, OFFSET_LOW_HALF, 0x00007B84, OFFSET_HIGH_HALF, 0x00008A75),
        (0x3C92D41E, FUNCT3_LH, OFFSET_LOW_HALF, 0xFFFFD41E, OFFSET_HIGH_HALF, 0x00003C92),
        (0x3C92D41E, FUNCT3_LHU, OFFSET_LOW_HALF, 0x0000D41E, OFFSET_HIGH_HALF, 0x00003C92),
    )
    for word, funct3, off_a, exp_a, off_b, exp_b in lane_cases:
        dut.mem_data.value = word
        dut.funct3.value = funct3
        dut.addr_offset.value = off_a
        await _settle_and_assert(
            dut, exp_a, f"Aligned lane select word=0x{word:08X} funct3=0x{funct3:X} offset=0x{off_a:X}"
        )
        # Change only addr_offset to isolate halfword lane selection.
        dut.addr_offset.value = off_b
        await _settle_and_assert(
            dut, exp_b, f"Aligned lane toggle word=0x{word:08X} funct3=0x{funct3:X} offset=0x{off_b:X}"
        )

    # 2. Direct funct3 toggle (LH <-> LHU) on fixed mem_data and aligned addr_offset:
    #    Upper 16 bits flip between 0xFFFF and 0x0000 iff bit 15 of selected halfword is 1,
    #    independently of bit 7.
    toggle_cases = (
        (0x8A757B84, OFFSET_HIGH_HALF, 0xFFFF8A75, 0x00008A75),
        (0x8A757B84, OFFSET_LOW_HALF, 0x00007B84, 0x00007B84),
        (0x3C92D41E, OFFSET_LOW_HALF, 0xFFFFD41E, 0x0000D41E),
        (0x3C92D41E, OFFSET_HIGH_HALF, 0x00003C92, 0x00003C92),
    )
    for word, offset, exp_lh, exp_lhu in toggle_cases:
        dut.mem_data.value = word
        dut.addr_offset.value = offset
        dut.funct3.value = FUNCT3_LH
        await _settle_and_assert(
            dut, exp_lh, f"LH before toggle word=0x{word:08X} offset=0x{offset:X}"
        )
        dut.funct3.value = FUNCT3_LHU
        await _settle_and_assert(
            dut, exp_lhu, f"LHU after toggle word=0x{word:08X} offset=0x{offset:X}"
        )
        dut.funct3.value = FUNCT3_LH
        await _settle_and_assert(
            dut, exp_lh, f"LH return toggle word=0x{word:08X} offset=0x{offset:X}"
        )

    # 3. Halfword sign-extension boundary values (0x0000, 0x7FFF, 0x8000, 0xFFFF)
    #    on both aligned halfword lanes under LH and LHU.
    boundary_cases = (
        (0x7FFF0000, OFFSET_LOW_HALF, 0x00000000, 0x00000000),
        (0x7FFF0000, OFFSET_HIGH_HALF, 0x00007FFF, 0x00007FFF),
        (0xFFFF8000, OFFSET_LOW_HALF, 0xFFFF8000, 0x00008000),
        (0xFFFF8000, OFFSET_HIGH_HALF, 0xFFFFFFFF, 0x0000FFFF),
        (0x00007FFF, OFFSET_LOW_HALF, 0x00007FFF, 0x00007FFF),
        (0x00007FFF, OFFSET_HIGH_HALF, 0x00000000, 0x00000000),
        (0x8000FFFF, OFFSET_LOW_HALF, 0xFFFFFFFF, 0x0000FFFF),
        (0x8000FFFF, OFFSET_HIGH_HALF, 0xFFFF8000, 0x00008000),
    )
    for word, offset, exp_lh, exp_lhu in boundary_cases:
        dut.mem_data.value = word
        dut.addr_offset.value = offset
        dut.funct3.value = FUNCT3_LH
        await _settle_and_assert(
            dut, exp_lh, f"Boundary LH word=0x{word:08X} offset=0x{offset:X}"
        )
        dut.funct3.value = FUNCT3_LHU
        await _settle_and_assert(
            dut, exp_lhu, f"Boundary LHU word=0x{word:08X} offset=0x{offset:X}"
        )

    # 4. Unselected halfword isolation: varying only the unselected halfword of mem_data
    #    must leave load_data completely unchanged for both LH and LHU on both aligned lanes.
    unselected_patterns = (0x0000, 0xFFFF, 0x8000, 0x7FFF)
    isolation_cases = (
        (OFFSET_LOW_HALF, 0x7B84, FUNCT3_LH, 0x00007B84),
        (OFFSET_LOW_HALF, 0x7B84, FUNCT3_LHU, 0x00007B84),
        (OFFSET_LOW_HALF, 0xD41E, FUNCT3_LH, 0xFFFFD41E),
        (OFFSET_LOW_HALF, 0xD41E, FUNCT3_LHU, 0x0000D41E),
        (OFFSET_HIGH_HALF, 0x8A75, FUNCT3_LH, 0xFFFF8A75),
        (OFFSET_HIGH_HALF, 0x8A75, FUNCT3_LHU, 0x00008A75),
        (OFFSET_HIGH_HALF, 0x3C92, FUNCT3_LH, 0x00003C92),
        (OFFSET_HIGH_HALF, 0x3C92, FUNCT3_LHU, 0x00003C92),
    )
    for offset, selected_half, funct3, expected in isolation_cases:
        dut.addr_offset.value = offset
        dut.funct3.value = funct3
        for other_half in unselected_patterns:
            if offset == OFFSET_LOW_HALF:
                word = (other_half << 16) | selected_half
            else:
                word = (selected_half << 16) | other_half
            dut.mem_data.value = word
            await _settle_and_assert(
                dut,
                expected,
                f"Unselected halfword isolation selected=0x{selected_half:04X} "
                f"other=0x{other_half:04X} offset=0x{offset:X} funct3=0x{funct3:X}",
            )
