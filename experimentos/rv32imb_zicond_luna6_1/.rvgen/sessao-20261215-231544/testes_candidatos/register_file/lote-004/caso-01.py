import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rs1_read_follows_address_selection(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    expected_value = 0x5A3C1E07
    dut.rd_addr.value = 0x01
    dut.rd_data.value = expected_value
    dut.rd_write.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    dut.rs1_addr.value = 0x00
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 for x0, observed 0x{observed:08X}"
    )

    dut.rs1_addr.value = 0x01
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == expected_value, (
        f"Expected 0x{expected_value:08X} for x1, observed 0x{observed:08X}"
    )
