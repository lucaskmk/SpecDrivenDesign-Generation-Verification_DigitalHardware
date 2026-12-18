import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_hold_and_falling_edge_immunity(dut):
    """Verify pc retains its captured value between rising clk edges when rst is 0."""
    initial_pc = 0x00000100
    high_phase_next_pc = 0x00000200
    low_phase_next_pc = 0x00000300

    dut.clk.value = 0
    dut.rst.value = 0
    dut.next_pc.value = initial_pc

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    # Support capture: latch initial nonzero value on rising edge of clk.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.pc.value)
    assert observed == initial_pc, (
        f"Expected initial captured pc=0x{initial_pc:08X}, got 0x{observed:08X}"
    )

    # Inter-edge change while clk remains steady high.
    dut.next_pc.value = high_phase_next_pc
    await Timer(1, unit="ns")
    observed = int(dut.pc.value)
    assert observed == initial_pc, (
        f"Expected pc=0x{initial_pc:08X} to hold while clk is high, got 0x{observed:08X}"
    )

    # Falling-edge immunity across high-to-low transition of clk.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.pc.value)
    assert observed == initial_pc, (
        f"Expected pc=0x{initial_pc:08X} to hold across falling edge, got 0x{observed:08X}"
    )

    # Inter-edge change while clk remains steady low.
    dut.next_pc.value = low_phase_next_pc
    await Timer(1, unit="ns")
    observed = int(dut.pc.value)
    assert observed == initial_pc, (
        f"Expected pc=0x{initial_pc:08X} to hold while clk is low, got 0x{observed:08X}"
    )

    # Confirming synchronous capture of newest next_pc on subsequent rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.pc.value)
    assert observed == low_phase_next_pc, (
        f"Expected pc=0x{low_phase_next_pc:08X} after rising edge, got 0x{observed:08X}"
    )
