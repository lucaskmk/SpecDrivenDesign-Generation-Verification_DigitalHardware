import cocotb
from cocotb.triggers import Timer


def format_load(read_data, address_low, width, load_unsigned):
    if width == 0x2:
        return read_data
    if width == 0x3:
        return 0x00000000

    if width == 0x0:
        bits = 8
        value = (read_data >> (8 * address_low)) & 0xFF
    else:
        bits = 16
        value = (read_data >> (16 * (address_low >> 1))) & 0xFFFF

    if not load_unsigned and value & (1 << (bits - 1)):
        value |= (0xFFFFFFFF << bits) & 0xFFFFFFFF
    return value


@cocotb.test()
async def test_unsigned_byte_address_selection(dut):
    word = 0x12348078
    dut.read_data.value = word
    dut.address_low.value = 0x1
    dut.width.value = 0x0
    dut.load_unsigned.value = 1

    await Timer(1, unit="ns")
    expected = format_load(word, 0x1, 0x0, 1)
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

    dut.address_low.value = 0x3
    await Timer(1, unit="ns")
    expected = format_load(word, 0x3, 0x0, 1)
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
