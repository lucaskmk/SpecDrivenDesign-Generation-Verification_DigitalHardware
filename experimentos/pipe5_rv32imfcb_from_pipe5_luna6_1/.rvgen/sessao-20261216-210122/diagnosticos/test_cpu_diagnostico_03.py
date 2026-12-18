import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_repeated_sw_reaches_mem(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00002023  # sw x0, 0(x0)
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(2, unit="ns")
    dut.rst.value = 0

    for _ in range(6):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 1, f"expected data_write=1 for repeated SW, observed {observed}"
