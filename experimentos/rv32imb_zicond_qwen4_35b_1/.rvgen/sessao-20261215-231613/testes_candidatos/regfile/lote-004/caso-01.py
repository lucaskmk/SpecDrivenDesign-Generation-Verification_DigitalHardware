import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_write_enable_gating(dut):
    # Focal behavior: a rising clock edge with rd_write deasserted ('0') must
    # prevent any architectural register update, even when rd_addr matches a
    # previously loaded register and rd_data presents a different word.

    TARGET = 0x07          # one ordinary nonzero register (x7)
    V_OLD = 0xDEADBEEF     # value committed before the gated edge
    V_NEW = 0xCAFEBABE     # distinguishable value presented while gated

    # Drive every declared input port to a known value. Hold clk low and rst
    # high to establish the asynchronous zero state.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = TARGET
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = TARGET
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # A single clock source for the DUT (positional units avoids keyword drift).
    clock = Clock(dut.clk, 10, "ns")
    cocotb.start_soon(clock.start())

    # Reset is asynchronous: the read ports are forced to zero combinationally.
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 during reset, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )

    # Deassert reset; synchronous operation resumes and the register stays
    # zero until a write commits.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 after reset deassertion, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )

    # Support: commit a write that loads TARGET with V_OLD on a rising edge.
    dut.rd_addr.value = TARGET
    dut.rd_write.value = 1
    dut.rd_data.value = V_OLD
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Witness: the combinational read reflects the committed value V_OLD
    # before the gated edge.
    assert int(dut.rs1_data.value) == V_OLD, (
        "expected rs1_data = 0x{:08X} after committed write, "
        "observed 0x{:08X}".format(V_OLD, int(dut.rs1_data.value))
    )

    # Focal stimulus: a subsequent rising edge with rd_write deasserted,
    # rd_addr still targeting TARGET, and rd_data carrying the different V_NEW.
    dut.rd_addr.value = TARGET
    dut.rd_write.value = 0
    dut.rd_data.value = V_NEW
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Observation: the register is unchanged; it still reads V_OLD, not V_NEW.
    assert int(dut.rs1_data.value) == V_OLD, (
        "expected rs1_data = 0x{:08X} (unchanged: write gated by rd_write = 0), "
        "observed 0x{:08X}".format(V_OLD, int(dut.rs1_data.value))
    )
