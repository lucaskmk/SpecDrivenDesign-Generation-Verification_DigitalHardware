import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_holds_during_stable_high_clk_without_edge(dut):
    # Single clock for the DUT; all observations use only public ports.
    clock = Clock(dut.clk, 10, units="ns")
    cocotb.start_soon(clock.start())

    # Initialize all inputs before the first observation.
    dut.rst.value = 1
    dut.next_pc.value = 0xDEADBEEF
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"async reset support: expected pc=0x00000000, got {hex(int(dut.pc.value))}"
    )

    # Move to the low phase and deassert reset away from any capturing edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    dut.next_pc.value = 0x12345678
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"pre-edge hold support: expected pc=0x00000000, got {hex(int(dut.pc.value))}"
    )

    # Support: one capturing 0 -> 1 edge copies the nonzero next_pc verbatim.
    await RisingEdge(dut.clk)
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x12345678, (
        f"rising-edge load support: expected pc=0x12345678, got {hex(int(dut.pc.value))}"
    )

    # Focal behavior: clk is stable high, rst is low, and no 0 -> 1 transition
    # occurs. Change next_pc once; pc must not follow it during this interval.
    dut.next_pc.value = 0xA5A5A5A5
    await Timer(2, units="ns")
    assert int(dut.pc.value) == 0x12345678, (
        f"high-level no-edge hold: expected pc=0x12345678, got {hex(int(dut.pc.value))}"
    )
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x12345678, (
        f"high-level no-edge hold: expected pc=0x12345678, got {hex(int(dut.pc.value))}"
    )
