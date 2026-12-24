import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_write_disabled_edge_keeps_register(dut):
    """A rising edge with we low leaves the addressed nonzero register unchanged."""
    target_register = 0x0A
    offered_data = 0xA5A5A5A5

    # Drive every input to a known value and assert the asynchronous reset.
    dut.clk.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = target_register
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release reset while the clock is low.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present a destination and a value different from the stored zero,
    # with writing disabled, and let them settle before the edge.
    dut.rd_addr.value = target_register
    dut.rd_data.value = offered_data
    dut.we.value = 0
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"x{target_register} after a rising edge with we=0 "
        f"(rd_data=0x{offered_data:08X}): expected 0x00000000, "
        f"observed 0x{observed:08X}"
    )
