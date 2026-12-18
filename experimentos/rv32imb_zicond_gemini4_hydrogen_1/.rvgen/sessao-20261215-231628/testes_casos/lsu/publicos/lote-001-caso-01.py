import cocotb
from cocotb.triggers import Timer


def _expected_signed_byte(word: int, offset: int) -> int:
    byte_val = (word >> (offset * 8)) & 0xFF
    if byte_val & 0x80:
        return 0xFFFFFF00 | byte_val
    return byte_val


@cocotb.test()
async def test_lsu_signed_byte_lane_selection(dut):
    """Verify signed byte lane selection and per-lane sign extension across all four byte offsets."""
    word = 0x81129334

    dut.data_width.value = 0x0
    dut.load_unsigned.value = 0
    dut.mem_read_data.value = word

    for offset in (0x0, 0x1, 0x2, 0x3):
        dut.addr_low.value = offset
        await Timer(1, unit="ns")

        expected = _expected_signed_byte(word, offset)
        observed = int(dut.load_data.value)
        assert observed == expected, (
            f"load_data mismatch for LB at addr_low=0x{offset:01X} "
            f"with mem_read_data=0x{word:08X}: "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )
