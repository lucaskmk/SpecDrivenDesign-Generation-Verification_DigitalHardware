import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_unsigned_byte_zero_extension(dut):
    """Verify LBU byte lane selection and zero-extension across all offsets."""
    vectors = [
        # Pattern A: alternating byte MSBs (byte 0: +, byte 1: -, byte 2: +, byte 3: -)
        (0x8A7BC31E, 0x0, 0x0000001E),
        (0x8A7BC31E, 0x1, 0x000000C3),
        (0x8A7BC31E, 0x2, 0x0000007B),
        (0x8A7BC31E, 0x3, 0x0000008A),
        # Pattern B: inverted byte MSBs (byte 0: -, byte 1: +, byte 2: -, byte 3: +)
        (0x71823CE1, 0x0, 0x000000E1),
        (0x71823CE1, 0x1, 0x0000003C),
        (0x71823CE1, 0x2, 0x00000082),
        (0x71823CE1, 0x3, 0x00000071),
        # Byte boundary values with MSB set
        (0x00000080, 0x0, 0x00000080),
        (0x000000FF, 0x0, 0x000000FF),
    ]

    dut.width.value = 0x0
    dut.is_unsigned.value = 1

    for raw_data, addr_offset, expected in vectors:
        dut.raw_data.value = raw_data
        dut.addr_offset.value = addr_offset
        await Timer(1, unit="ns")

        observed = int(dut.load_data.value)
        assert observed == expected, (
            f"load_data mismatch for LBU (width=0x0, is_unsigned=1, "
            f"raw_data=0x{raw_data:08X}, addr_offset=0x{addr_offset:X}): "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )
