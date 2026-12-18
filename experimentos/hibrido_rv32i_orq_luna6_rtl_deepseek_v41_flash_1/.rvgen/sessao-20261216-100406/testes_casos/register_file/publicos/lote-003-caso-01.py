import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rs2_read_port_selects_written_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x0
    dut.rs2_addr.value = 0x0
    dut.rd_addr.value = 0x0
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rd_addr.value = 0x0D
    dut.rd_data.value = 0xA53C7E91
    dut.rd_write.value = 1
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    dut.rd_write.value = 0

    dut.rs2_addr.value = 0x0D
    await Timer(1, unit="ns")

    observed = int(dut.rs2_data.value)
    assert observed == 0xA53C7E91, (
        f"Expected rs2_data=0xA53C7E91, observed 0x{observed:08X}"
    )
