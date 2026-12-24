import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_data_write_low(dut):
    """Asynchronous reset: rst = 1 forces data_write to 0 with no clock edge."""
    # Drive every input port to a known value; the clock is held low (no edge).
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013  # NOP (addi x0, x0, 0)
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset: only simulation time passes, no rising edge occurs.
    await Timer(1, unit="ns")

    observed = str(dut.data_write.value)
    assert observed == "0", (
        f"data_write during asynchronous reset: expected 0, observed {observed}"
    )
