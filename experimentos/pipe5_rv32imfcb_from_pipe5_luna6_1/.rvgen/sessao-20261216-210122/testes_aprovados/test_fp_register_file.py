import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_clears_fp_reads(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x0F
    dut.fs3_addr.value = 0x1F
    dut.fd_addr.value = 0x00
    dut.fd_data.value = 0x12345678
    dut.fd_write.value = 0
    dut.wb_forward_enable.value = 1
    dut.wb_forward_addr.value = 0x0F
    dut.wb_forward_data.value = 0xFEDCBA98

    await Timer(1, unit="ns")

    assert (
        int(dut.fs1_data.value),
        int(dut.fs2_data.value),
        int(dut.fs3_data.value),
    ) == (0x00000000, 0x00000000, 0x00000000), "Expected reset to clear all FP read outputs"
