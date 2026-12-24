import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer


WRITTEN_WORD = 0xC3A55A96
CHANGED_WORD = 0x5A3CC3A5


@cocotb.test()
async def test_fp_regfile_f0_stored_read_after_commit(dut):
    """A write to f0 committed by one rising edge is read back from stored state
    once write enable is low, even though the write data input has changed."""
    # Drive every input to a known value before anything is read.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x0B
    dut.raddr3.value = 0x16
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000

    # Support: asynchronous reset pulse (no clock running yet) to get a known
    # all-zero register state, then release with write enable low.
    dut.rst.value = 1
    await Timer(2, unit="ns")
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Set up the write away from the rising edge.
    await FallingEdge(dut.clk)
    dut.we.value = 1
    dut.waddr.value = 0x00
    dut.wdata.value = WRITTEN_WORD

    # Focal: exactly one rising edge commits the write to f0.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert write enable and change the write data before the next rising
    # edge; the write address still equals the read address on port 1.
    dut.we.value = 0
    dut.wdata.value = CHANGED_WORD
    dut.waddr.value = 0x00
    dut.raddr1.value = 0x00
    await Timer(1, unit="ns")

    assert int(dut.we.value) == 0, (
        f"we: expected 0x0 before the stored-path read, observed 0x{int(dut.we.value):X}"
    )

    value = dut.rdata1.value
    assert value.is_resolvable, (
        f"rdata1 at address 0x00: expected a fully resolved 32-bit word "
        f"0x{WRITTEN_WORD:08X}, observed unresolved value {value}"
    )

    observed = int(value)
    assert observed != 0x00000000, (
        f"rdata1 at address 0x00: expected 0x{WRITTEN_WORD:08X} (f0 is writable), "
        f"observed 0x{observed:08X}"
    )
    assert observed != CHANGED_WORD, (
        f"rdata1 at address 0x00 with we low: expected stored word 0x{WRITTEN_WORD:08X}, "
        f"observed current wdata 0x{observed:08X}"
    )
    assert observed == WRITTEN_WORD, (
        f"rdata1 at address 0x00 after commit: expected 0x{WRITTEN_WORD:08X}, "
        f"observed 0x{observed:08X}"
    )
