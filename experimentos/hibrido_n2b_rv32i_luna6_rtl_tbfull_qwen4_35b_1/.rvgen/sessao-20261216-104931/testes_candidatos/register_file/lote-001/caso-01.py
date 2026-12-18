import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_clocked_write_read_back(dut):
    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Drive every input port to a known value. Reset is held deasserted;
    # the write transaction below establishes the register content, so no
    # prior stored value or reset assertion is required.
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    # Let the initial inputs settle before the first clock edge.
    await Timer(1, unit="ns")

    # Representative nonzero register: x5.
    target_addr = 0x05
    pattern = 0xDEADBEEF

    # Assert the write enable with a distinguishable data pattern while
    # reset is deasserted. The write is captured on the rising edge of clk.
    dut.rd_addr.value = target_addr
    dut.rd_data.value = pattern
    dut.rd_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Select the written register on both read ports. Reads are
    # asynchronous, so no further clock edge is required.
    dut.rs1_addr.value = target_addr
    dut.rs2_addr.value = target_addr

    # Allow the asynchronous read outputs to settle.
    await Timer(1, unit="ns")

    # Both read ports must return the stored pattern.
    assert int(dut.rs1_data.value) == pattern, (
        f"expected rs1_data 0x{pattern:08X} for x{target_addr}, "
        f"observed {int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == pattern, (
        f"expected rs2_data 0x{pattern:08X} for x{target_addr}, "
        f"observed {int(dut.rs2_data.value):08X}"
    )
