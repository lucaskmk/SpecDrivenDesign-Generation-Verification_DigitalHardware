import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_forces_fetch_address_zero(dut):
    """While rst is high, instr_addr is zero without any clock edge."""
    # clk is held low so that no rising edge occurs during the check.
    dut.clk.value = 0
    dut.instr_data.value = 0x0000006F
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{observed:08X}"
    )
