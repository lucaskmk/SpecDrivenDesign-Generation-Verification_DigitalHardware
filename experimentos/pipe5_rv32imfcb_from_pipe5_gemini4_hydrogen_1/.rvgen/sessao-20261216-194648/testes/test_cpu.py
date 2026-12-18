import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_instr_addr(dut):
    """Verify asynchronous reset clears instr_addr to 0x00000000 without a clock edge."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"Expected instr_addr=0x00000000 while rst=1, got 0x{observed:08X}"
    )
