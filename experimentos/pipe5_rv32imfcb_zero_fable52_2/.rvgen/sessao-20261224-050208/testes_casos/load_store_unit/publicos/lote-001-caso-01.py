import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sb_store_data_passes_through_unshifted_unmasked(dut):
    """SB (funct3 = 0x0) at addr offset 0x3 leaves store_data_out equal to store_data_in."""
    store_value = 0xDEADBEEF  # four pairwise distinct non-zero bytes, non-zero upper bits
    unrelated_read_word = 0x13572468  # shares no byte with the store value

    dut.funct3.value = 0x0
    dut.addr.value = 0x00000013
    dut.mem_read.value = 0
    dut.mem_write.value = 1
    dut.store_data_in.value = store_value
    dut.read_data.value = unrelated_read_word

    await Timer(1, unit="ns")

    expected = store_value
    observed = int(dut.store_data_out.value)
    assert observed == expected, (
        f"store_data_out mismatch for SB at addr offset 0x3 with store_data_in "
        f"0x{store_value:08X} (must be unshifted and unmasked): "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
