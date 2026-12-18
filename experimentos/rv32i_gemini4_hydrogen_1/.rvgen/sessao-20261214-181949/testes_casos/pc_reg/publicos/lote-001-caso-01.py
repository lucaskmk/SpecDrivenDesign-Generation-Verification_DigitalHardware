import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_async_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.next_pc.value = 0xABCD1234

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    # Support step: capture a non-zero value on a rising clock edge with rst low
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    captured = int(dut.pc.value)
    expected_captured = 0xABCD1234
    assert captured == expected_captured, (
        f"Expected captured pc=0x{expected_captured:08X}, got 0x{captured:08X}"
    )

    # Assert rst high while clk stays steady high and next_pc remains non-zero
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.pc.value)
    expected_reset = 0x00000000
    assert observed == expected_reset, (
        f"Expected pc=0x{expected_reset:08X} after async reset, got 0x{observed:08X}"
    )
