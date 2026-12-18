import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_wb_forwarding_when_ex_mem_is_ineligible(dut):
    dut.fs1_addr.value = 0x07
    dut.fs2_addr.value = 0x08
    dut.fs3_addr.value = 0x09

    dut.fs1_data_in.value = 0x13579BDF
    dut.fs2_data_in.value = 0x2468ACE0
    dut.fs3_data_in.value = 0xA5C3697E

    dut.ex_mem_fp_write.value = 0x0
    dut.ex_mem_fp_load.value = 0x0
    dut.ex_mem_fd.value = 0x0A
    dut.ex_mem_fp_result.value = 0x0F1E2D3C

    dut.mem_wb_fp_write.value = 0x1
    dut.mem_wb_fd.value = 0x07
    dut.mem_wb_fp_data.value = 0xC3D2E1F0

    await Timer(1, unit="ns")

    assert int(dut.fs1_data_out.value) == 0xC3D2E1F0, (
        "Expected fs1 to select MEM/WB data 0xC3D2E1F0"
    )
    assert int(dut.fs2_data_out.value) == 0x2468ACE0, (
        "Expected fs2 to pass through input data 0x2468ACE0"
    )
    assert int(dut.fs3_data_out.value) == 0xA5C3697E, (
        "Expected fs3 to pass through input data 0xA5C3697E"
    )
