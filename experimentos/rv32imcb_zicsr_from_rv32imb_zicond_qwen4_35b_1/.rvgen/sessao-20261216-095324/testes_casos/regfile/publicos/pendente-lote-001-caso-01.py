import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_sync_write_commit(dut):
    # Drive every declared input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x05
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Support path: assert reset to establish the zero state.
    await Timer(2, unit="ns")

    # Support path: deassert reset and allow signal settling.
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # Public observation before the rising edge: reading the target address
    # (0x05) yields 0x00000000, inherited from the reset state.
    # rs1_addr is already set to 0x05; no clock edge is needed for this
    # combinational read.
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 before commit, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )

    # Focal stimulus: present a write request with rd_write asserted,
    # nonzero rd_addr (0x05), and a distinguishable nonzero rd_data.
    dut.rd_write.value = 1
    dut.rd_addr.value = 0x05
    dut.rd_data.value = 0xDEADBEEF

    # Commit on a rising clock edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Public observation after the rising edge: reading the same address
    # via rs1_addr yields the committed value combinationally, without
    # an additional clock edge.
    assert int(dut.rs1_data.value) == 0xDEADBEEF, (
        "expected rs1_data = 0xDEADBEEF after commit, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )
