import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_regfile_write_commit(dut):
    # Single clock for the DUT (clk is a declared input port)
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Initialize every declared input to a known value
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Asynchronous reset takes effect immediately, then deassert it
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present one write to a nonzero register (x1) before the rising edge
    dut.rs1_addr.value = 0x01
    dut.rd_addr.value = 0x01
    dut.rd_write.value = 1
    dut.rd_data.value = 0x12345678

    # Commit on the rising edge, then let the asynchronous read port settle
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Focused check: a committed nonzero-address write must be readable.
    # The reported DUT bug discards every nonzero-address write, so this
    # reads back 0x00000000 instead of the committed value.
    assert int(dut.rs1_data.value) == 0x12345678, (
        "Expected rs1_data=0x12345678 after committing write to x1, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
