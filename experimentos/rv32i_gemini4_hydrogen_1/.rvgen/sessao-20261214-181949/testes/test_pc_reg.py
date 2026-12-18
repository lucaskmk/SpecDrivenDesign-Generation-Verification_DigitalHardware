import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_capture(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.next_pc.value = 0x12345678

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.pc.value)
    expected = 0x12345678
    assert observed == expected, f"Expected pc=0x{expected:08X}, got 0x{observed:08X}"
