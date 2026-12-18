import cocotb
from cocotb.triggers import RisingEdge, Timer
from cocotb.clock import Clock


@cocotb.test()
async def test_write_disabled_preserves_register(dut):
    """Write-disabled transaction does not modify the addressed register."""
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.read_addr1.value = 0x00
    dut.read_addr2.value = 0x00
    dut.write_enable.value = 0
    dut.write_addr.value = 0x00
    dut.write_data.value = 0x00000000

    # Single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Asynchronous active-high reset: assert, let outputs settle, then deassert.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support path: preload a known nonzero register and read it back.
    target_addr = 0x07
    preload_value = 0xDEADBEEF

    dut.read_addr1.value = target_addr
    dut.read_addr2.value = 0x00
    dut.write_enable.value = 1
    dut.write_addr.value = target_addr
    dut.write_data.value = preload_value

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Witness the preload (support only, not new coverage).
    observed = int(dut.read_data1.value)
    assert observed == preload_value, (
        f"Preload witness: read_data1 for register 0x{target_addr:02X} "
        f"should be 0x{preload_value:08X}, got 0x{observed:08X}"
    )

    # Focal behavior: write-disabled transaction targeting the same register
    # with a distinguishable replacement value.
    replacement_value = 0x12345678

    dut.write_enable.value = 0
    dut.write_addr.value = target_addr
    dut.write_data.value = replacement_value

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Read the same register: it must still hold the preloaded value.
    observed = int(dut.read_data1.value)
    assert observed == preload_value, (
        f"Focal: after a write-disabled transaction targeting register "
        f"0x{target_addr:02X} with data 0x{replacement_value:08X}, "
        f"read_data1 should remain 0x{preload_value:08X}, "
        f"got 0x{observed:08X}"
    )
