import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_div_unit_smoke_divu(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.start.value = 0
    dut.div_op.value = 0x1
    dut.dividend.value = 0x00000014
    dut.divisor.value = 0x00000003
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    for _ in range(32):
        await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x00000006, (
        f"Expected DIVU result 0x00000006, got 0x{observed:08X}"
    )
