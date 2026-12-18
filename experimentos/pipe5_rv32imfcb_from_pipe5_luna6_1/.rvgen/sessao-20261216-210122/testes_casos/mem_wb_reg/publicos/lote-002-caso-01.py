import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_mem_wb_preserves_zero_destination(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.valid_in.value = 1
    dut.rd_addr_in.value = 0x00
    dut.reg_write_in.value = 1
    dut.write_data_in.value = 0xA5963C7E

    await Timer(1, unit="ns")
    assert (
        int(dut.valid_out.value),
        int(dut.rd_addr_out.value),
        int(dut.reg_write_out.value),
        int(dut.write_data_out.value),
    ) == (0, 0x00, 0, 0x00000000), (
        "Expected reset outputs (0, 0x00, 0, 0x00000000)"
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert (
        int(dut.valid_out.value),
        int(dut.rd_addr_out.value),
        int(dut.reg_write_out.value),
        int(dut.write_data_out.value),
    ) == (1, 0x00, 1, 0xA5963C7E), (
        "Expected captured WB fields with preserved x0 destination "
        "(1, 0x00, 1, 0xA5963C7E)"
    )
