import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_write_ignored(dut):
    """A write-enabled transaction targeting x0 is ignored: address 0 reads zero."""
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.read_addr1.value = 0x0
    dut.read_addr2.value = 0x0
    dut.write_enable.value = 0
    dut.write_addr.value = 0x0
    dut.write_data.value = 0x00000000

    # Asynchronous active-high reset: let it settle without any clock edge.
    await Timer(1, unit="ns")

    # Deassert reset without applying a clock edge; the register file stays at
    # the reset-established zero baseline.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal stimulus: write-enabled transaction, nonzero data, target address 0.
    dut.write_enable.value = 1
    dut.write_addr.value = 0x0
    dut.write_data.value = 0xDEADBEEF

    # Sample the write on a rising clock edge.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Both read ports select address 0 and must still return zero.
    expected = 0x00000000
    observed1 = int(dut.read_data1.value)
    observed2 = int(dut.read_data2.value)
    assert observed1 == expected, (
        f"read_data1 should be 0x{expected:08X} after a write to x0, "
        f"got 0x{observed1:08X}"
    )
    assert observed2 == expected, (
        f"read_data2 should be 0x{expected:08X} after a write to x0, "
        f"got 0x{observed2:08X}"
    )
