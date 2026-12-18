import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_complete_idle_state_during_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.funct3.value = 0x0
    dut.dividend.value = 0x00000000
    dut.divisor.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    ready = int(dut.ready.value)
    busy = int(dut.busy.value)
    done = int(dut.done.value)

    assert ready == 1, f"Expected ready=1 during reset, observed {ready}"
    assert busy == 0, f"Expected busy=0 during reset, observed {busy}"
    assert done == 0, f"Expected done=0 during reset, observed {done}"
