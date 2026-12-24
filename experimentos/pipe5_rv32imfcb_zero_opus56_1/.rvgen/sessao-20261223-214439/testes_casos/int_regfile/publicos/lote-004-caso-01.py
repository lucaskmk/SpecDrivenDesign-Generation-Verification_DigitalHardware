import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_bypass_port2_only_match(dut):
    """Read port 2 selects a pending write using its own address."""
    destination = 0x0A
    expected = 0xA50A3C96

    # Drive every input to a known value and apply the asynchronous reset.
    # clk stays low for the whole test, so no rising edge can commit a write.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Only read port 2 addresses the pending write; port 1 stays at x0.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = destination
    dut.rd_addr.value = destination
    dut.rd_data.value = expected
    dut.we.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs2_data.value)
    assert observed == expected, (
        f"rs2_data mismatch when only rs2_addr matches the pending write: "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
