import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_word_passthrough_invariance(dut):
    """Verify full-word pass-through invariance across addr_offset and is_unsigned."""
    test_words = (
        0x89ABCDEF,
        0x76543210,
        0x00000000,
        0x7FFFFFFF,
        0x80000000,
        0xFFFFFFFF,
    )

    for word in test_words:
        for offset in (0x0, 0x1, 0x2, 0x3):
            for is_unsigned in (0, 1):
                dut.raw_data.value = word
                dut.addr_offset.value = offset
                dut.width.value = 0x2
                dut.is_unsigned.value = is_unsigned

                await Timer(1, unit="ns")

                observed = int(dut.load_data.value)
                assert observed == word, (
                    f"load_data mismatch for LW pass-through "
                    f"(raw_data=0x{word:08X}, addr_offset=0x{offset:X}, "
                    f"width=0x2, is_unsigned={is_unsigned}): "
                    f"expected 0x{word:08X}, got 0x{observed:08X}"
                )
