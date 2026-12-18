import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_write_disabled_preserves_stored_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x05
    dut.rd_data.value = 0x13579BDF
    dut.rd_write.value = 0
    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0x00000000

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Establish and read back the stored value.
    dut.rd_write.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    support_value = int(dut.rs1_data.value)
    assert support_value == 0x13579BDF, (
        f"expected support read value 0x13579BDF, observed 0x{support_value:08X}"
    )

    # Select the same destination with a different data value, but disable writing.
    dut.rd_write.value = 0
    dut.rd_data.value = 0x2468ACE0
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x13579BDF, (
        f"expected write-disabled register value 0x13579BDF, "
        f"observed 0x{observed:08X}"
    )
