import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def lw_returns_full_memory_word(dut):
    """LW passes the whole 32-bit source word to load_data unmodified."""
    # Four distinct bytes with a negative low byte, so byte or halfword
    # truncation and extension all differ from the full word.
    source_word = 0x7FC35A91

    dut.funct3.value = 0x2
    dut.is_mem.value = 1
    dut.addr_low.value = 0x0
    dut.data_read_data.value = source_word

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    assert observed == source_word, (
        f"LW load_data: expected 0x{source_word:08X}, observed 0x{observed:08X}"
    )
