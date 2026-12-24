import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


WRITE_DATA = 0xFFFFFFFF
ZERO_INDEX = 0x00


def check_both_ports_zero(dut, stage):
    """Assert that both read ports return zero for register index zero."""
    observed1 = int(dut.rdata1.value)
    observed2 = int(dut.rdata2.value)
    assert observed1 == 0x00000000, (
        f"{stage}: expected rdata1=0x00000000 for raddr1=0x00, "
        f"observed 0x{observed1:08X}"
    )
    assert observed2 == 0x00000000, (
        f"{stage}: expected rdata2=0x00000000 for raddr2=0x00, "
        f"observed 0x{observed2:08X}"
    )


@cocotb.test()
async def test_regfile_write_to_x0_is_ignored(dut):
    """A write request to index zero never changes x0, before or after the committing edge."""
    # Drive every input to a known value before anything else.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.raddr1.value = ZERO_INDEX
    dut.raddr2.value = ZERO_INDEX
    dut.we.value = 0
    dut.waddr.value = ZERO_INDEX
    dut.wdata.value = 0x00000000

    # Support: asynchronous reset pulse for an all-zero baseline (no clock edge needed).
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: single clock for the committing edge.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Align stimulus just after a rising edge so the request is stable well before the next one.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Focal: both read ports on index zero, pending write to index zero with all-ones data.
    dut.raddr1.value = ZERO_INDEX
    dut.raddr2.value = ZERO_INDEX
    dut.waddr.value = ZERO_INDEX
    dut.wdata.value = WRITE_DATA
    dut.we.value = 1
    await Timer(1, unit="ns")

    # Before any committing edge: no bypass of the write data for x0.
    check_both_ports_zero(dut, "write to x0 pending, before the rising edge")

    # Hold the request across exactly one rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After the edge, request still active: x0 still reads zero.
    check_both_ports_zero(dut, "after one rising edge with the write to x0 still active")

    # Deassert the write enable (before the next rising edge) and sample from storage.
    dut.we.value = 0
    await Timer(1, unit="ns")

    check_both_ports_zero(dut, "after the write enable is deasserted")

    # Leave the DUT quiescent.
    dut.we.value = 0
    dut.waddr.value = ZERO_INDEX
    dut.wdata.value = 0x00000000
    dut.raddr1.value = ZERO_INDEX
    dut.raddr2.value = ZERO_INDEX
    await Timer(1, unit="ns")
