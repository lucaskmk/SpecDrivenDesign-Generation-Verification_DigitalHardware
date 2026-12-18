import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_forwarding_unit(dut):
    dut.fs1_addr.value = 0x01
    dut.fs2_addr.value = 0x02
    dut.fs3_addr.value = 0x03
    dut.fs1_data_in.value = 0x13579BDF
    dut.fs2_data_in.value = 0x2468ACE0
    dut.fs3_data_in.value = 0xA5C3697E
    dut.ex_mem_fp_write.value = 0x1
    dut.ex_mem_fp_load.value = 0x0
    dut.ex_mem_fd.value = 0x03
    dut.ex_mem_fp_result.value = 0x0F1E2D3C
    dut.mem_wb_fp_write.value = 0x0
    dut.mem_wb_fd.value = 0x04
    dut.mem_wb_fp_data.value = 0xC3D2E1F0

    await Timer(1, unit="ns")
    assert int(dut.fs3_data_out.value) == 0x0F1E2D3C, "Expected EX/MEM forwarding to fs3: 0x0F1E2D3C"
