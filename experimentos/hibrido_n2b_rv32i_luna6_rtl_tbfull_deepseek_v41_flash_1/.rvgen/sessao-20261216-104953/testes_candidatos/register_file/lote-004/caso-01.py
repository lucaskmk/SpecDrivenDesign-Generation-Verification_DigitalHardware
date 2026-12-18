import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_write_to_x0_is_ignored(dut):
    """A write request targeting x0 is ignored: x0 stays zero and other registers keep their values."""
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous reset: assert rst high, wait, then deassert without a clock edge.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Prerequisite smoke check: x0 reads zero asynchronously after reset.
    dut.rs1_addr.value = 0x00
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 for x0 after reset, observed 0x%08X"
        % int(dut.rs1_data.value)
    )

    # Support: commit a distinguishable value to x1 through an enabled write.
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x01
    dut.rd_addr.value = 0x01
    dut.rd_data.value = 0xDEADBEEF
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Confirm the x1 write committed and is visible through the asynchronous read.
    assert int(dut.rs1_data.value) == 0xDEADBEEF, (
        "expected rs1_data = 0xDEADBEEF for x1 after write, observed 0x%08X"
        % int(dut.rs1_data.value)
    )

    # Focal: present a write request targeting x0 with nonzero data and let the
    # synchronous write opportunity pass.
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Stop driving the write request and read x0 asynchronously.
    dut.rd_write.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 for x0 after write attempt, observed 0x%08X"
        % int(dut.rs1_data.value)
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        "expected rs2_data = 0x00000000 for x0 after write attempt, observed 0x%08X"
        % int(dut.rs2_data.value)
    )

    # The previously written nonzero register must be unchanged.
    dut.rs1_addr.value = 0x01
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == 0xDEADBEEF, (
        "expected rs1_data = 0xDEADBEEF for x1 after x0 write attempt, observed 0x%08X"
        % int(dut.rs1_data.value)
    )
