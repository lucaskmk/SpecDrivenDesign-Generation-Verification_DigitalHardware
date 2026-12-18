import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_instr_addr_zero(dut):
    """Verify asynchronous active-high reset forces instr_addr to 0x00000000."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    expected = 0x00000000
    observed = int(dut.instr_addr.value)
    assert observed == expected, (
        f"Expected instr_addr=0x{expected:08X} while rst=1, got 0x{observed:08X}"
    )
