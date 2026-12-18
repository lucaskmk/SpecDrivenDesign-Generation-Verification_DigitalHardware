import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def accepts_valid_division_after_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.consume.value = 0
    dut.operation.value = 0x0C
    dut.operand1.value = 0x3F800000  # 1.0
    dut.operand2.value = 0x40400000  # 3.0
    dut.rounding_mode.value = 0x0  # RNE

    await Timer(1, unit="ns")
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.ready.value)
    assert observed == 1, f"Expected ready=1 before acceptance, observed {observed}"

    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    observed = int(dut.busy.value)
    assert observed == 1, f"Expected busy=1 after acceptance, observed {observed}"
    observed = int(dut.ready.value)
    assert observed == 0, f"Expected ready=0 after acceptance, observed {observed}"
    observed = int(dut.done.value)
    assert observed == 0, f"Expected done=0 after acceptance, observed {observed}"
