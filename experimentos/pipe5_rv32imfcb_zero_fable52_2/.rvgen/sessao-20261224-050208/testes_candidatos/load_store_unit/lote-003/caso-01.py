import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lw_aligned_word_passes_read_data_unchanged(dut):
    """LW (funct3 = 0x2) at a word-aligned address passes read_data to load_data bit for bit."""
    funct3_lw = 0x2
    aligned_addr = 0x00001000
    # Bytes 0x4B, 0xE1, 0xA2, 0x7C are pairwise distinct, with byte MSBs 0, 1, 1, 0
    # and halfword MSBs 0 (0x4BE1) and 1 (0xA27C). Any byte or halfword selection,
    # sign-extended or zero-extended, differs from the full word.
    read_word = 0x4BE1A27C
    # Shares no byte with read_word (0x5D, 0x90, 0xF1, 0x36).
    store_word = 0x5D90F136

    dut.funct3.value = funct3_lw & 0x7
    dut.addr.value = aligned_addr & 0xFFFFFFFF
    dut.mem_read.value = 1
    dut.mem_write.value = 0
    dut.store_data_in.value = store_word & 0xFFFFFFFF
    dut.read_data.value = read_word & 0xFFFFFFFF

    await Timer(1, unit="ns")

    load_value = dut.load_data.value

    # Resolution check without relying on LogicArray attributes: int() raises
    # ValueError when any bit is not a plain 0 or 1.
    try:
        observed = int(load_value)
        resolved = True
    except ValueError:
        observed = None
        resolved = False

    assert resolved, (
        f"load_data is not fully resolved for LW at addr 0x{aligned_addr:08X} "
        f"with read_data 0x{read_word:08X}: expected 0x{read_word:08X}, "
        f"observed {load_value}"
    )

    expected = read_word
    assert observed == expected, (
        f"load_data mismatch for LW (funct3 0x{funct3_lw:X}) at addr "
        f"0x{aligned_addr:08X} with read_data 0x{read_word:08X}: "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
