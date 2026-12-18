import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_invalid_input_produces_bubble(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.bubble.value = 0
    dut.valid_in.value = 0
    dut.rd_addr_in.value = 0x0
    dut.result_in.value = 0x00000000
    dut.reg_write_in.value = 0
    dut.is_load_in.value = 0
    dut.mem_write_in.value = 0
    dut.mem_width_in.value = 0x0
    dut.mem_addr_in.value = 0x00000000
    dut.store_data_in.value = 0x00000000

    await Timer(1, unit="ns")
    dut.rst.value = 0

    dut.bubble.value = 0
    dut.valid_in.value = 0
    dut.rd_addr_in.value = 0x15
    dut.result_in.value = 0x13579BDF
    dut.reg_write_in.value = 1
    dut.is_load_in.value = 1
    dut.mem_write_in.value = 1
    dut.mem_width_in.value = 0x3
    dut.mem_addr_in.value = 0x2468ACE3
    dut.store_data_in.value = 0x89ABCDEF

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = (
        int(dut.valid_out.value),
        int(dut.rd_addr_out.value),
        int(dut.result_out.value),
        int(dut.reg_write_out.value),
        int(dut.is_load_out.value),
        int(dut.mem_write_out.value),
        int(dut.mem_width_out.value),
        int(dut.mem_addr_out.value),
        int(dut.store_data_out.value),
    )
    expected = (0, 0x0, 0x00000000, 0, 0, 0, 0x0, 0x00000000, 0x00000000)
    assert observed == expected, (
        f"Expected invalid input to produce all-zero bubble outputs {expected}, "
        f"observed {observed}"
    )
