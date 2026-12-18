import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_idle_after_reset_release(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.funct3.value = 0x4
    dut.dividend.value = 0x00000000
    dut.divisor.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    for cycle in range(4):
        if cycle:
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

        ready = int(dut.ready.value)
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert ready == 1, f"Expected ready=1 after reset release, observed {ready}"
        assert busy == 0, f"Expected busy=0 after reset release, observed {busy}"
        assert done == 0, f"Expected done=0 after reset release, observed {done}"
