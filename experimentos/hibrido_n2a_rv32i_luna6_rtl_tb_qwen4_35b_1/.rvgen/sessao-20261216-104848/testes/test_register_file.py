import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_read_zero(dut):
    """Smoke test: with rst asserted, read port 1 returns 0x00000000."""
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.read_addr1.value = 0x1
    dut.read_addr2.value = 0x2
    dut.write_enable.value = 0
    dut.write_addr.value = 0x0
    dut.write_data.value = 0x00000000

    # Reset is asynchronous and active high: let the outputs settle
    # without applying any clock edge.
    await Timer(1, unit="ns")

    expected = 0x00000000
    observed = int(dut.read_data1.value)
    assert observed == expected, (
        f"read_data1 should be 0x{expected:08X} while rst=1 and read_addr1=0x1, "
        f"got 0x{observed:08X}"
    )
