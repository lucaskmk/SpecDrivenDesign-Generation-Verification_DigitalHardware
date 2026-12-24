import cocotb
from cocotb.triggers import Timer


async def settle():
    """Let combinational logic and clock edges settle."""
    await Timer(1, unit="ns")


@cocotb.test()
async def test_write_to_x0_is_ignored(dut):
    """An enabled write addressed to x0 leaves x0 reading zero on both ports."""
    # Known inputs, with both read ports selecting x0
    dut.clk.value = 0
    dut.rst.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await settle()

    # Assert and release the asynchronous reset while the clock is low
    dut.rst.value = 1
    await settle()
    dut.rst.value = 0
    await settle()

    # One enabled write of a nonzero word to x0 across a rising edge
    dut.we.value = 1
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    await settle()
    dut.clk.value = 1
    await settle()
    dut.clk.value = 0
    await settle()

    # Disable writing and clear the write data before observing
    dut.we.value = 0
    dut.rd_data.value = 0x00000000
    await settle()

    observed_rs1 = int(dut.rs1_data.value)
    observed_rs2 = int(dut.rs2_data.value)
    assert observed_rs1 == 0x00000000, (
        "rs1_data for x0 after an enabled write to x0: "
        f"expected 0x00000000, observed 0x{observed_rs1:08X}"
    )
    assert observed_rs2 == 0x00000000, (
        "rs2_data for x0 after an enabled write to x0: "
        f"expected 0x00000000, observed 0x{observed_rs2:08X}"
    )
