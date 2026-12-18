import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_store_data_full_width_passthrough(dut):
    """data_write_data must equal store_data bit for bit, even for a byte store."""
    # Store cycle with byte width; every input is driven to a known value.
    # addr, data_read_data and funct3 are distinct from store_data so that
    # crossed wiring would be detected. addr is aligned for a byte access.
    store_value = 0xA5C3E7B9   # upper 24 bits are non-zero
    dut.addr.value = 0x00001236
    dut.store_data.value = store_value
    dut.funct3.value = 0x1
    dut.mem_write.value = 1
    dut.width_in.value = 0x0   # byte: narrowest width
    dut.data_read_data.value = 0x8C7D6E9F

    # Combinational unit: let the inputs settle
    await Timer(1, unit="ns")

    observed = int(dut.data_write_data.value)
    assert observed == store_value, (
        f"data_write_data mismatch for byte store: expected 0x{store_value:08X}, "
        f"observed 0x{observed:08X}"
    )

    # The upper 24 bits must be preserved despite the byte width
    expected_upper = store_value >> 8
    observed_upper = observed >> 8
    assert observed_upper == expected_upper, (
        f"data_write_data upper 24 bits mismatch: expected 0x{expected_upper:06X}, "
        f"observed 0x{observed_upper:06X}"
    )
