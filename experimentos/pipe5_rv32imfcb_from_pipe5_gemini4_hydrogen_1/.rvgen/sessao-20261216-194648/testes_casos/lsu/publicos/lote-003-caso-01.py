import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_word_load_passthrough(dut):
    """Verify combinational LW 32-bit pass-through across signed and unsigned modes."""
    mem_word = 0x89ABCDEF

    for load_unsigned in (0, 1):
        dut.addr_low.value = 0x0
        dut.data_width.value = 0x2
        dut.load_unsigned.value = load_unsigned
        dut.mem_read_data.value = mem_word

        await Timer(1, unit="ns")

        observed = int(dut.load_data.value)
        assert observed == mem_word, (
            f"load_data mismatch for LW (data_width=0x2, addr_low=0x0, "
            f"load_unsigned={load_unsigned}): "
            f"expected 0x{mem_word:08X}, got 0x{observed:08X}"
        )
