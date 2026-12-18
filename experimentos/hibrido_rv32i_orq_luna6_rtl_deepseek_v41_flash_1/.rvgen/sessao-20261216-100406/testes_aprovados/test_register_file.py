import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_reads_zero(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x0
    dut.rs2_addr.value = 0x1
    dut.rd_addr.value = 0x2
    dut.rd_data.value = 0xA5A55A5A
    dut.rd_write.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0, f"Expected rs1_data=0x00000000 for x0, observed 0x{observed:08X}"
