import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_to_nonzero_register(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value before any observation.
    # Select x5 on both read ports and as the write destination.
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x05
    dut.rd_addr.value = 0x05
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.rst.value = 1

    # Asynchronous reset asserted without waiting for a clock edge.
    await Timer(1, unit="ns")

    # Support witness: reset establishes the known zero baseline for x5.
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data=0x00000000 after reset for rs1_addr=0x05, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        "expected rs2_data=0x00000000 after reset for rs2_addr=0x05, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )

    # Deassert reset without a clock edge; baseline remains zero.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data=0x00000000 after reset deassertion for rs1_addr=0x05, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )

    # Focal behavior: enabled write to a representative nonzero register x5.
    # Present the write inputs before the rising edge and keep them stable.
    dut.rd_addr.value = 0x05
    dut.rd_data.value = 0xDEADBEEF
    dut.rd_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Public observation: the selected register's read output presents the
    # written value on both read ports.
    assert int(dut.rs1_data.value) == 0xDEADBEEF, (
        "expected rs1_data=0xDEADBEEF after enabled write to x5, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0xDEADBEEF, (
        "expected rs2_data=0xDEADBEEF after enabled write to x5, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )
