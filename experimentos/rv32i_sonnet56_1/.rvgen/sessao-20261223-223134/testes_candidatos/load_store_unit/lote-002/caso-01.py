import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def data_width_is_word_code_when_not_memory_access(dut):
    """With is_mem deasserted, data_width is the word code, not funct3(1 downto 0)."""
    funct3_lb = 0x0
    addr_low = 0x0
    source_word = 0x7FC35A91
    word_code = 0x2

    dut.funct3.value = funct3_lb
    dut.is_mem.value = 0
    dut.addr_low.value = addr_low
    dut.data_read_data.value = source_word

    await Timer(1, unit="ns")

    observed = int(dut.data_width.value)
    assert observed == word_code, (
        f"data_width with is_mem=0 and funct3=0x{funct3_lb:X}: "
        f"expected 0x{word_code:X}, observed 0x{observed:X}"
    )
