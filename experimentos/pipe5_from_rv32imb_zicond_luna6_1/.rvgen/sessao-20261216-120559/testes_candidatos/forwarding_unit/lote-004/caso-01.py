import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_wb_write_enable_exclusion(dut):
    dut.rs1_addr.value = 0x5
    dut.rs2_addr.value = 0x9
    dut.rs1_data_in.value = 0x13579BDF
    dut.rs2_data_in.value = 0x2468ACE0
    dut.ex_mem_reg_write.value = 0x0
    dut.ex_mem_is_load.value = 0x0
    dut.ex_mem_rd.value = 0x5
    dut.ex_mem_result.value = 0xA5A55A5A
    dut.mem_wb_reg_write.value = 0x0
    dut.mem_wb_rd.value = 0x5
    dut.mem_wb_data.value = 0x5A5AA5A5

    await Timer(1, unit="ns")

    observed_rs1 = int(dut.rs1_data_out.value)
    assert observed_rs1 == 0x13579BDF, (
        f"expected rs1_data_out 0x13579BDF, observed 0x{observed_rs1:08X}"
    )

    observed_rs2 = int(dut.rs2_data_out.value)
    assert observed_rs2 == 0x2468ACE0, (
        f"expected rs2_data_out 0x2468ACE0, observed 0x{observed_rs2:08X}"
    )
