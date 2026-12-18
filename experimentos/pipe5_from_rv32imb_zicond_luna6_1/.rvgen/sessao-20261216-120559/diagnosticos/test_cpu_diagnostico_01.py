import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_valid_store_reaches_mem(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00002023  # SW x0, 0(x0)
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    for _ in range(3):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 1, f"Expected data_write=1 for a valid SW in MEM, observed {observed}"
