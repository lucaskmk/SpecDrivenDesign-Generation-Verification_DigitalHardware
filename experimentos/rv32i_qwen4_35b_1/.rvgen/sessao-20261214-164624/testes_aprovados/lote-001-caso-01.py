import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reset_blocks_pc_update_during_clock_edges(dut):
    """A2: rising edges occurring while rst='1' leave pc at 0x00000000."""
    # Drive every input port to a known, mutually distinguishable non-zero
    # pattern. With jump='1' and branch_taken='1' the active selector would
    # load (rs1 + imm_i) with bit 0 cleared (= 0x64646464), and every other
    # selector rule would also produce a non-zero PC from pc=0x00000000, so
    # any accidental update during reset is clearly observable on pc.
    # No instruction stimulus is involved: pc_logic consumes only the
    # pre-decoded selector pair and operands.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_b.value = 0xDEADBEEF
    dut.imm_j.value = 0x12345678
    dut.imm_i.value = 0x55555555
    dut.rs1.value = 0x0F0F0F0F
    dut.branch_taken.value = 1
    dut.jump.value = 1

    # One single clock for the DUT; it keeps running for the whole reset
    # interval while rst stays asserted.
    clock = Clock(dut.clk, 10, units="ns")
    cocotb.start_soon(clock.start())

    # Support precondition (already witnessed by A1, not claimed as new
    # coverage): rst asserted with no edge pending holds pc at the reset
    # value at the beginning of the interval.
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 at the start of the reset interval, "
        f"got {int(dut.pc.value):#010x}"
    )

    # New factor: clock transitions inside the reset interval. After every
    # rising edge, and again between edges, pc must still read 0x00000000;
    # the registered next-PC selection stays inert while rst is asserted.
    for edge in range(1, 5):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        assert int(dut.pc.value) == 0x00000000, (
            f"expected pc=0x00000000 after rising edge {edge} during reset, "
            f"got {int(dut.pc.value):#010x}"
        )
        # Mid-cycle observation: pc must not depart from the reset value
        # between transitions either.
        await Timer(4, unit="ns")
        assert int(dut.pc.value) == 0x00000000, (
            f"expected pc=0x00000000 between rising edges during reset, "
            f"got {int(dut.pc.value):#010x}"
        )
