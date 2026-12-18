import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0
    dut.rs2_index.value = 0x1
    dut.rs3_index.value = 0x1F
    dut.rd_index.value = 0x0
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 after reset, observed 0x{observed:08X}"
    )
