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

    mask = (1 << bits) - 1
    if not load_unsigned and value & (1 << (bits - 1)):
        value |= 0xFFFFFFFF ^ mask
    return value


@cocotb.test()
async def test_signed_byte_clear_sign_bit(dut):
    dut.read_data.value = 0x12348078
    dut.address_low.value = 0x1
    dut.width.value = 0x0
    dut.load_unsigned.value = 0

    await Timer(1, unit="ns")
    expected = format_load(0x12348078, 0x1, 0x0, 0)
    observed = int(dut.result.value)
    assert expected == 0xFFFFFF80
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

    # Change only the selected byte's sign bit.
    dut.read_data.value = 0x12340078

    await Timer(1, unit="ns")
    expected = format_load(0x12340078, 0x1, 0x0, 0)
    observed = int(dut.result.value)
    assert expected == 0x00000000
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
