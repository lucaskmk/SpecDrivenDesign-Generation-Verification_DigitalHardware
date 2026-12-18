import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_clocked_verbatim_load(dut):
    clock = Clock(dut.clk, 10, "ns")
    clock.start()

    # Support only: asynchronous reset forces the known all-zero pc while
    # next_pc already carries the distinguishable value to be loaded.
    dut.rst.value = 1
    dut.next_pc.value = 0x80000001
    await Timer(1, "ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"reset support expected 0x00000000, got {hex(int(dut.pc.value))}"
    )

    # Move away from the rising edge, then deassert rst alone.
    await FallingEdge(dut.clk)
    await Timer(1, "ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"reset support expected 0x00000000, got {hex(int(dut.pc.value))}"
    )
    dut.rst.value = 0
    await Timer(1, "ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"pre-edge pc expected 0x00000000, got {hex(int(dut.pc.value))}"
    )

    # Focal behavior: one rising edge with rst deasserted captures next_pc verbatim.
    await RisingEdge(dut.clk)
    await Timer(1, "ns")
    assert int(dut.pc.value) == 0x80000001, (
        f"expected 0x80000001, got {hex(int(dut.pc.value))}"
    )
