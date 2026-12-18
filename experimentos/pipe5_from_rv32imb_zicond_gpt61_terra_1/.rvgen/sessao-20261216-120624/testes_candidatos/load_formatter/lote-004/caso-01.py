import cocotb
from cocotb.triggers import Timer


def format_load(read_data, address_low, width, load_unsigned):
    if width == 0x0:
        value = (read_data >> (8 * address_low)) & 0xFF
        if not load_unsigned and value & 0x80:
            value |= 0xFFFFFF00
        return value
    if width == 0x1:
        value = (read_data >> (16 * (address_low >> 1))) & 0xFFFF
        if not load_unsigned and value & 0x8000:
            value |= 0xFFFF0000
        return value
    if width == 0x2:
        return read_data
    return 0x00000000


@cocotb.test()
async def test_reserved_width_returns_zero(dut):
    read_data = 0x12A5C37E
    address_low = 0x2
    load_unsigned = 1

    dut.read_data.value = read_data
    dut.address_low.value = address_low
    dut.width.value = 0x0
    dut.load_unsigned.value = load_unsigned
    await Timer(1, unit="ns")

    expected = format_load(read_data, address_low, 0x0, load_unsigned)
    observed = int(dut.result.value)
    assert expected == 0x000000A5 and observed == expected, (
        f"Expected 0x000000A5, observed 0x{observed:08X}"
    )

    dut.width.value = 0x3
    await Timer(1, unit="ns")

    expected = format_load(read_data, address_low, 0x3, load_unsigned)
    observed = int(dut.result.value)
    assert expected == 0x00000000 and observed == expected, (
        f"Expected 0x00000000, observed 0x{observed:08X}"
    )
