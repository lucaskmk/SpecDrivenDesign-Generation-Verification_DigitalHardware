import cocotb
from cocotb.triggers import Timer


async def _drive_and_check(dut, raw_data, addr_offset, is_unsigned, expected):
    dut.raw_data.value = raw_data
    dut.addr_offset.value = addr_offset
    dut.width.value = 0x1
    dut.is_unsigned.value = is_unsigned

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"load_data mismatch for halfword width 0x1 "
        f"(raw_data=0x{raw_data:08X}, addr_offset=0x{addr_offset:X}, "
        f"is_unsigned={is_unsigned}): expected 0x{expected:08X}, got 0x{observed:08X}"
    )


@cocotb.test()
async def test_load_unit_halfword_lane_and_extension(dut):
    # Distinguishable halfword patterns with opposite MSBs and distinct internal bytes:
    # 0x81237456 -> low halfword 0x7456 (sign bit 0), high halfword 0x8123 (sign bit 1)
    # 0x71238456 -> low halfword 0x8456 (sign bit 1), high halfword 0x7123 (sign bit 0)
    signed_cases = [
        (0x81237456, 0x0, 0, 0x00007456),
        (0x81237456, 0x1, 0, 0x00007456),
        (0x81237456, 0x2, 0, 0xFFFF8123),
        (0x81237456, 0x3, 0, 0xFFFF8123),
        (0x71238456, 0x0, 0, 0xFFFF8456),
        (0x71238456, 0x1, 0, 0xFFFF8456),
        (0x71238456, 0x2, 0, 0x00007123),
        (0x71238456, 0x3, 0, 0x00007123),
    ]

    unsigned_cases = [
        (0x81237456, 0x0, 1, 0x00007456),
        (0x81237456, 0x1, 1, 0x00007456),
        (0x81237456, 0x2, 1, 0x00008123),
        (0x81237456, 0x3, 1, 0x00008123),
        (0x71238456, 0x0, 1, 0x00008456),
        (0x71238456, 0x1, 1, 0x00008456),
        (0x71238456, 0x2, 1, 0x00007123),
        (0x71238456, 0x3, 1, 0x00007123),
    ]

    boundary_cases = [
        # Low-half sign-bit boundary values (0x0000, 0x7FFF, 0x8000, 0xFFFF)
        (0x00000000, 0x0, 0, 0x00000000),
        (0x00007FFF, 0x0, 0, 0x00007FFF),
        (0x00008000, 0x0, 0, 0xFFFF8000),
        (0x0000FFFF, 0x0, 0, 0xFFFFFFFF),
        (0x00000000, 0x0, 1, 0x00000000),
        (0x00007FFF, 0x0, 1, 0x00007FFF),
        (0x00008000, 0x0, 1, 0x00008000),
        (0x0000FFFF, 0x0, 1, 0x0000FFFF),
        # High-half sign-bit boundary values with distinct low halfword
        (0x00005A3C, 0x2, 0, 0x00000000),
        (0x7FFF5A3C, 0x2, 0, 0x00007FFF),
        (0x80005A3C, 0x2, 0, 0xFFFF8000),
        (0xFFFF5A3C, 0x2, 0, 0xFFFFFFFF),
        (0x7FFF5A3C, 0x2, 1, 0x00007FFF),
        (0x80005A3C, 0x2, 1, 0x00008000),
        (0xFFFF5A3C, 0x2, 1, 0x0000FFFF),
    ]

    for raw_data, addr_offset, is_unsigned, expected in (
        signed_cases + unsigned_cases + boundary_cases
    ):
        await _drive_and_check(dut, raw_data, addr_offset, is_unsigned, expected)
