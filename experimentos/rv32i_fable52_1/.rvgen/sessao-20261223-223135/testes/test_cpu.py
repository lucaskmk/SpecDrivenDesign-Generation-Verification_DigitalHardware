import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_drives_instr_addr_to_zero(dut):
    """Smoke test: asynchronous active-high reset forces instr_addr (PC) to 0x00000000."""
    # Drive every input port to a known value (no clock edge is applied).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = 0x00000013  # NOP (addi x0, x0, 0)
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Assert the asynchronous reset and only wait for settling time.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{observed:08X}"
    )
