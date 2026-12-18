import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_reset_dominates_capturing_edges(dut):
    # Single clock for the DUT: 10 ns period, first rising edge at 5 ns.
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    # Initialize all inputs and establish the asynchronous reset value.
    dut.rst.value = 1
    dut.next_pc.value = 0xDEADBEEF
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"async reset setup: expected 0x00000000, got 0x{int(dut.pc.value):08X}"
    )

    # Hold rst active across complete clock periods while next_pc is nonzero
    # and changing. Every rising edge during reset must be ignored.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"reset-active edge 1: expected 0x00000000, got 0x{int(dut.pc.value):08X}"
    )

    await FallingEdge(dut.clk)
    dut.next_pc.value = 0x12345678
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"reset-active edge 2: expected 0x00000000, got 0x{int(dut.pc.value):08X}"
    )

    await FallingEdge(dut.clk)
    dut.next_pc.value = 0xCAFEBABE
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"reset-active edge 3: expected 0x00000000, got 0x{int(dut.pc.value):08X}"
    )

    # Prepare the post-reset load value while reset is still active, away from
    # any rising edge, so rst and next_pc are not changed at a capture point.
    await FallingEdge(dut.clk)
    dut.next_pc.value = 0x00000010
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"reset-active edge 4: expected 0x00000000, got 0x{int(dut.pc.value):08X}"
    )

    # Release reset mid-low, away from a capture point. Deasserting rst alone
    # must not load; pc stays at the reset constant until the next rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"after rst deassert, before edge: expected 0x00000000, got 0x{int(dut.pc.value):08X}"
    )

    # Support witness: the first capturing edge after reset loads next_pc verbatim.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000010, (
        f"first load after reset: expected 0x00000010, got 0x{int(dut.pc.value):08X}"
    )
