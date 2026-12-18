import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_reset_deassertion_stability(dut):
    target_pc = 0x00000004
    zero_pc = 0x00000000

    dut.clk.value = 0
    dut.rst.value = 1
    dut.next_pc.value = target_pc

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    observed_reset = int(dut.pc.value)
    assert observed_reset == zero_pc, (
        f"Expected pc=0x{zero_pc:08X} during active reset, got 0x{observed_reset:08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_after_release = int(dut.pc.value)
    assert observed_after_release == zero_pc, (
        f"Expected pc=0x{zero_pc:08X} after reset deassertion without clock edge, "
        f"got 0x{observed_after_release:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed_after_clk = int(dut.pc.value)
    assert observed_after_clk == target_pc, (
        f"Expected pc=0x{target_pc:08X} after first rising clock edge, "
        f"got 0x{observed_after_clk:08X}"
    )
