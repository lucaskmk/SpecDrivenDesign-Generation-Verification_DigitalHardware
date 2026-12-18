import cocotb
from cocotb.triggers import Timer


async def _drive_and_check_signed_byte(dut, raw_data: int, addr_offset: int, expected: int) -> None:
    dut.raw_data.value = raw_data
    dut.addr_offset.value = addr_offset
    dut.width.value = 0x0
    dut.is_unsigned.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"signed byte load mismatch for raw_data=0x{raw_data:08X}, "
        f"addr_offset=0x{addr_offset:01X}, width=0x0, is_unsigned=0: "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )


@cocotb.test()
async def test_load_unit_signed_byte_lane_selection(dut):
    """Verify signed byte lane selection and sign extension across all offsets and sign polarities."""
    # Pattern A: four distinct bytes with mixed sign bits (0x1E [+], 0xC3 [-], 0x7B [+], 0x8A [-])
    pattern_a_cases = [
        (0x8A7BC31E, 0x0, 0x0000001E),
        (0x8A7BC31E, 0x1, 0xFFFFFFC3),
        (0x8A7BC31E, 0x2, 0x0000007B),
        (0x8A7BC31E, 0x3, 0xFFFFFF8A),
    ]

    # Pattern B: inverted-sign-bit twin word (0xE1 [-], 0x3C [+], 0x82 [-], 0x71 [+])
    pattern_b_cases = [
        (0x71823CE1, 0x0, 0xFFFFFFE1),
        (0x71823CE1, 0x1, 0x0000003C),
        (0x71823CE1, 0x2, 0xFFFFFF82),
        (0x71823CE1, 0x3, 0x00000071),
    ]

    # Byte sign-bit boundary values at byte offset 0x0
    boundary_cases = [
        (0x00000000, 0x0, 0x00000000),
        (0x0000007F, 0x0, 0x0000007F),
        (0x00000080, 0x0, 0xFFFFFF80),
        (0x000000FF, 0x0, 0xFFFFFFFF),
    ]

    for raw_data, addr_offset, expected in pattern_a_cases + pattern_b_cases + boundary_cases:
        await _drive_and_check_signed_byte(dut, raw_data, addr_offset, expected)
