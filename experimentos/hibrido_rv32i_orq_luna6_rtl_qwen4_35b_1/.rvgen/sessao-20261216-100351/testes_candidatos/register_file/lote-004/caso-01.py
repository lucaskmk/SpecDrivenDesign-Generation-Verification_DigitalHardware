import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_read_port_updates_asynchronously_on_address_change(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0x12345678
    dut.rd_write.value = 1
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    dut.rd_write.value = 0

    dut.rs1_addr.value = 0x07
    dut.rs2_addr.value = 0x07
    await Timer(1, unit="ns")

    observed_before = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed_before == (0x12345678, 0x12345678), (
        "expected both read ports to show x7 value 0x12345678, "
        f"observed {observed_before}"
    )

    # Keep the clock low while changing only rs1_addr.
    dut.rs1_addr.value = 0x00
    await Timer(1, unit="ns")

    observed_after = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed_after == (0x00000000, 0x12345678), (
        "expected asynchronous rs1 read of x0 to be 0x00000000 while "
        f"rs2 continues reading x7 as 0x12345678, observed {observed_after}"
    )
