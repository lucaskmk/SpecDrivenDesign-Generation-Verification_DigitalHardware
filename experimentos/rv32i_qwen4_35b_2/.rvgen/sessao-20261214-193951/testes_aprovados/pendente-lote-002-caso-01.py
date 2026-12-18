import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


def read_output(dut, name):
    """Read a 32-bit output port from the DUT and return its integer value."""
    return int(getattr(dut, name).value)


@cocotb.test()
async def test_write_commit_on_rising_edge(dut):
    """TC-07: A rising edge with rd_write='1' and rst='0' commits rd_data
    bit-exactly into x[rd_addr] for a non-zero rd_addr. The stored value is
    then readable through the asynchronous read ports without any further
    clock edge.
    """
    # Start a single clock for the DUT (clk is a declared input port).
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Drive every input port to a known value before the first observation.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # --- Support prefix: reset assertion (witnessed by smoke test) ---
    # rst is asynchronous and level-sensitive: no clock edge is needed.
    await Timer(1, unit="ns")

    # Witness: reset forces both read ports to zero combinationally.
    rs1 = read_output(dut, "rs1_data")
    rs2 = read_output(dut, "rs2_data")
    assert rs1 == 0x00000000, (
        "expected rs1_data=0x00000000 during reset, observed 0x%08X" % rs1
    )
    assert rs2 == 0x00000000, (
        "expected rs2_data=0x00000000 during reset, observed 0x%08X" % rs2
    )

    # --- Support prefix: reset release (witnessed by lote-001-caso-01) ---
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Witness: after reset release, the all-zero state is readable.
    TARGET_ADDR = 0x0C    # x12, a non-zero register
    WRITE_DATA = 0xA5A55A5A  # distinct from the current zero contents

    # Support: pre-edge read of the target address to attribute the value
    # change to the committing edge (not a separate focal behavior).
    dut.rs1_addr.value = TARGET_ADDR
    await Timer(1, unit="ns")
    pre_write = read_output(dut, "rs1_data")
    assert pre_write == 0x00000000, (
        "expected rs1_data=0x00000000 after reset release for x[0x%02X], "
        "observed 0x%08X" % (TARGET_ADDR, pre_write)
    )

    # --- Focal behavior: write commit on the rising edge ---
    # With rst held inactive and clock quiescent, set up a single committed write.
    dut.rd_addr.value = TARGET_ADDR
    dut.rd_data.value = WRITE_DATA
    dut.rd_write.value = 1

    # Wait for one rising clock edge (the committing edge).
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")  # settle after the edge

    # Deassert write enable: this was a single committed write cycle.
    dut.rd_write.value = 0

    # Select the written register on the first read port.
    dut.rs1_addr.value = TARGET_ADDR

    # Observe the read result after a settle delay without advancing the clock.
    await Timer(1, unit="ns")
    rs1_after = read_output(dut, "rs1_data")
    assert rs1_after == WRITE_DATA, (
        "expected rs1_data=0x%08X after committed write to x[0x%02X], "
        "observed 0x%08X" % (WRITE_DATA, TARGET_ADDR, rs1_after)
    )

    # Verify the read-back is asynchronous and the value persists:
    # the observed value persists without any further clock edge.
    await Timer(5, unit="ns")
    rs1_persist = read_output(dut, "rs1_data")
    assert rs1_persist == WRITE_DATA, (
        "expected rs1_data=0x%08X to persist after committed write, "
        "observed 0x%08X" % (WRITE_DATA, rs1_persist)
    )
