import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_register_file_writable_f0(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x01
    dut.fs3_addr.value = 0x1F
    dut.fd_addr.value = 0x00
    dut.fd_data.value = 0xA5C37E19
    dut.fd_write.value = 0
    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0x5A3C81E6

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.fd_write.value = 1
    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert int(dut.fs1_data.value) == 0xA5C37E19, (
        f"Expected f0 read to return 0xA5C37E19, "
        f"observed 0x{int(dut.fs1_data.value):08X}"
    )
