import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_store_data_passes_full_word_for_byte_store_at_offset(dut):
    """data_write_data carries all 32 store bits for an SB at byte offset 3."""
    # Four distinct nonzero bytes expose lane shifting, replication and masking.
    store_value = 0xA7962B15
    # A clearly different word exposes a swap of the load and store sources.
    read_data = 0xF4E3D2C1

    # EX side is unrelated to this behavior; it is only held at defined values.
    dut.ex_funct3.value = 0x0
    dut.ex_addr_lo.value = 0x0
    # Byte-size store encoding (SB) at a nonzero address offset.
    dut.mem_funct3.value = 0x0
    dut.mem_addr_lo.value = 0x3
    dut.mem_store_value.value = store_value
    dut.data_read_data.value = read_data

    await Timer(1, unit="ns")

    observed = dut.data_write_data.value
    bits = str(observed)
    assert len(bits) == 32 and set(bits) <= {"0", "1"}, (
        f"data_write_data: expected 32 binary bits, observed {bits}"
    )
    assert int(observed) == store_value, (
        f"data_write_data: expected 0x{store_value:08X}, "
        f"observed 0x{int(observed):08X}"
    )
