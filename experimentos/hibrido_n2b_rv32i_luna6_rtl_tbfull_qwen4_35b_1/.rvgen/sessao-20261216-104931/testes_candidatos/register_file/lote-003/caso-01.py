import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_write_not_visible_before_rising_edge(dut):
    # Representative nonzero register: x5 (an interior writable address).
    REG = 0x05
    PRIOR = 0x12345678
    NEW = 0x9ABCDEF0

    # Drive every input port to a known value. Reset is held deasserted
    # (rst = 0) for the whole case; no reset is asserted here.
    dut.rst.value = 0
    dut.rs1_addr.value = REG
    dut.rs2_addr.value = REG
    dut.rd_addr.value = REG
    dut.rd_data.value = PRIOR
    dut.rd_write.value = 0

    # Single clock for the DUT.
    clock = Clock(dut.clk, 20, unit="ns")
    clock.start()

    # Synchronize to the running clock before relying on edges for writes.
    # This guarantees the clock is toggling and the DUT is in a known state,
    # so the initialization write below is committed on a real rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Support path: a clocked write stores PRIOR into x5.
    # Write enable is asserted before the rising edge that commits it.
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rd_write.value = 0

    # Support path: asynchronous readback confirms PRIOR on both ports.
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == PRIOR, (
        f"expected rs1_data 0x{PRIOR:08X} after the initialization write, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == PRIOR, (
        f"expected rs2_data 0x{PRIOR:08X} after the initialization write, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )

    # Focal behavior: the same register x5 is selected on the write port
    # and on both asynchronous read ports. Present a different pattern with
    # write enable asserted while reset stays deasserted.
    dut.rd_addr.value = REG
    dut.rd_data.value = NEW
    dut.rd_write.value = 1

    # Observe in the window before the next rising edge. The write is not
    # visible yet, so both read ports must still present the prior value.
    await Timer(4, unit="ns")
    assert int(dut.rs1_data.value) == PRIOR, (
        f"expected rs1_data 0x{PRIOR:08X} before the rising edge, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == PRIOR, (
        f"expected rs2_data 0x{PRIOR:08X} before the rising edge, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )

    # Rising edge: the qualifying write becomes visible.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After the rising edge, both read ports present the newly written pattern.
    assert int(dut.rs1_data.value) == NEW, (
        f"expected rs1_data 0x{NEW:08X} after the rising edge, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == NEW, (
        f"expected rs2_data 0x{NEW:08X} after the rising edge, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )
