import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_load_is_not_forwarded(dut):
    dut.fs1_addr.value = 0x03
    dut.fs2_addr.value = 0x0A
    dut.fs3_addr.value = 0x12

    dut.fs1_data_in.value = 0x13579BDF
    dut.fs2_data_in.value = 0x2468ACE0
    dut.fs3_data_in.value = 0xA5C3697E

    dut.ex_mem_fp_write.value = 0x1
    dut.ex_mem_fp_load.value = 0x1
    dut.ex_mem_fd.value = 0x12
    dut.ex_mem_fp_result.value = 0x0F1E2D3C

    dut.mem_wb_fp_write.value = 0x0
    dut.mem_wb_fd.value = 0x07
    dut.mem_wb_fp_data.value = 0xC3D2E1F0

    await Timer(1, unit="ns")

    assert int(dut.fs1_data_out.value) == 0x13579BDF, (
        "Expected nonmatching fs1 to pass through: 0x13579BDF"
    )
    assert int(dut.fs2_data_out.value) == 0x2468ACE0, (
        "Expected nonmatching fs2 to pass through: 0x2468ACE0"
    )
    assert int(dut.fs3_data_out.value) == 0xA5C3697E, (
        "Expected matching fs3 to pass through because EX/MEM is a load: "
        "0xA5C3697E"
    )
