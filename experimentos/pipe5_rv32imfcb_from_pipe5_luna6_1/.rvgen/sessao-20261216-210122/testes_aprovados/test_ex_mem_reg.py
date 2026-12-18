import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_reg_bubble(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.bubble.value = 1
    dut.valid_in.value = 1
    dut.rd_addr_in.value = 9
    dut.result_in.value = 0xECA86420
    dut.reg_write_in.value = 1
    dut.is_load_in.value = 1
    dut.mem_write_in.value = 1
    dut.mem_width_in.value = 0x2
    dut.mem_addr_in.value = 0x10203041
    dut.store_data_in.value = 0x76543210

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert (
        int(dut.valid_out.value),
        int(dut.rd_addr_out.value),
        int(dut.result_out.value),
        int(dut.reg_write_out.value),
        int(dut.is_load_out.value),
        int(dut.mem_write_out.value),
        int(dut.mem_width_out.value),
        int(dut.mem_addr_out.value),
        int(dut.store_data_out.value),
    ) == (0, 0, 0, 0, 0, 0, 0, 0, 0), "Expected bubble outputs all zero"
