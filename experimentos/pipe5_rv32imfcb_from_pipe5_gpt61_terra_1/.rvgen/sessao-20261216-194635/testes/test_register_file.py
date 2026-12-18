import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_read(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x01
    dut.rs2_index.value = 0x0F
    dut.rd_index.value = 0x01
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000, observed 0x{observed:08X}"
    )
