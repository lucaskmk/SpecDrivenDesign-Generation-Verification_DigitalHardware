import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_reg_file_async_reset(dut):
    """Verify asynchronous reset clears read port fs1_data to 0x00000000."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x0
    dut.fs2_addr.value = 0x1
    dut.fs3_addr.value = 0x2
    dut.fd_addr.value = 0x0
    dut.fd_data.value = 0x00000000
    dut.fp_reg_write.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.fs1_data.value)
    assert observed == 0x00000000, (
        f"Expected fs1_data = 0x00000000 when rst = 1, got 0x{observed:08X}"
    )
