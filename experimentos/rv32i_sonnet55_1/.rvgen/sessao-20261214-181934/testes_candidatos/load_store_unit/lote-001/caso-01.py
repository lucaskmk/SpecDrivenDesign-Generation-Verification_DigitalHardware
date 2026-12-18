import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_data_addr_passthrough(dut):
    """data_addr reproduces addr bit for bit: low bits unmasked, bit 31 kept."""
    # Non-trivial address: bit 31 set, low two bits = 0x3 (non-zero)
    addr_value = 0x80000003

    # Drive every input to a known value; the other inputs are distinct
    # non-trivial values that do not resemble the address, so crossed
    # wiring onto data_addr would be detected.
    dut.addr.value = addr_value
    dut.store_data.value = 0x13579BDF
    dut.funct3.value = 0x5          # LHU (canonical, not reserved)
    dut.mem_write.value = 1
    dut.width_in.value = 0x1
    dut.data_read_data.value = 0x2468ACE0

    # Let the combinational logic settle
    await Timer(1, unit="ns")

    expected = addr_value
    observed = int(dut.data_addr.value)
    assert observed == expected, (
        f"data_addr pass-through mismatch: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

    # Explicit checks of the focal facts: low two bits intact, bit 31 preserved
    assert (observed & 0x3) == 0x3, (
        f"data_addr low two bits masked: expected 0x3, "
        f"observed 0x{observed & 0x3:X}"
    )
    assert (observed >> 31) == 1, (
        f"data_addr bit 31 not preserved: expected 1, "
        f"observed {observed >> 31}"
    )
