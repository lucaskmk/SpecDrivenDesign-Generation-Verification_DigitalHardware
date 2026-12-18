import cocotb
from cocotb.triggers import Timer, RisingEdge


@cocotb.test()
async def test_read_port2_async_nonzero_selection(dut):
    """Read port 2 asynchronously reflects a stored nonzero register value."""
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.read_addr1.value = 0x0
    dut.read_addr2.value = 0x0
    dut.write_enable.value = 0
    dut.write_addr.value = 0x0
    dut.write_data.value = 0x00000000

    # Reset is asynchronous and active high: let it settle without a clock edge.
    await Timer(1, unit="ns")

    # Deassert reset so that register writes are not suppressed.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: establish a known nonzero register value via a write.
    target_addr = 0x5
    known_value = 0x13579BDF

    dut.write_enable.value = 1
    dut.write_addr.value = target_addr
    dut.write_data.value = known_value

    # Apply a single rising edge to sample the write.
    dut.clk.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Support verification: the written value is publicly observable.
    dut.read_addr2.value = target_addr
    await Timer(1, unit="ns")
    observed = int(dut.read_data2.value)
    assert observed == known_value, (
        f"support: read_data2 should be 0x{known_value:08X} at address "
        f"0x{target_addr:X} after the write, got 0x{observed:08X}"
    )

    # Disable writes and keep the clock stationary for the focal behavior.
    dut.write_enable.value = 0
    dut.write_addr.value = 0x0
    dut.write_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Focal behavior: vary only read port 2's selection, with no clock edge.
    # read_addr1 is held fixed and read_data1 is not observed, so this does
    # not introduce a second focal behavior.

    # Address zero always reads as zero.
    dut.read_addr2.value = 0x0
    await Timer(1, unit="ns")
    observed = int(dut.read_data2.value)
    assert observed == 0x00000000, (
        f"read_data2 should be 0x00000000 when read_addr2=0x0, "
        f"got 0x{observed:08X}"
    )

    # Nonzero address selects the stored value asynchronously, without a
    # clock edge between the address change and the observation.
    dut.read_addr2.value = target_addr
    await Timer(1, unit="ns")
    observed = int(dut.read_data2.value)
    assert observed == known_value, (
        f"read_data2 should be 0x{known_value:08X} when read_addr2="
        f"0x{target_addr:X} without a clock edge, got 0x{observed:08X}"
    )
