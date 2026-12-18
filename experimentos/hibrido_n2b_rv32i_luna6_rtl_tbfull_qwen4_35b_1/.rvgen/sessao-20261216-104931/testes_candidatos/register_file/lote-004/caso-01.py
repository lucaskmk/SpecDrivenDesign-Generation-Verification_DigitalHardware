import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_clears_registers(dut):
    # Initialize every declared input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    await Timer(1, unit="ns")

    # Support: qualifying clocked store of a distinguishable nonzero pattern
    # into an interior nonzero register (x5) while reset is inactive.
    target_addr = 0x05
    pattern = 0xDEADBEEF

    dut.rd_addr.value = target_addr
    dut.rd_data.value = pattern
    dut.rd_write.value = 1
    dut.rst.value = 0

    # Generate the single rising clock edge that commits the store.
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Deassert the write port and return clk low. No further rising edges
    # will be generated during the focal phase.
    dut.rd_write.value = 0
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Support: asynchronous readback of the committed pattern on both ports.
    dut.rs1_addr.value = target_addr
    dut.rs2_addr.value = target_addr
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == pattern, (
        f"expected rs1_data 0x{pattern:08X} for x{target_addr} before reset, "
        f"observed {int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == pattern, (
        f"expected rs2_data 0x{pattern:08X} for x{target_addr} before reset, "
        f"observed {int(dut.rs2_data.value):08X}"
    )

    # Focal: assert reset asynchronously. No clock transition is generated;
    # the clearing effect must be observable purely through the async ports.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Both read ports still select the previously written register and must
    # present all-zero while reset remains asserted.
    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data 0x00000000 for x{target_addr} while reset asserted, "
        f"observed {int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs2_data 0x00000000 for x{target_addr} while reset asserted, "
        f"observed {int(dut.rs2_data.value):08X}"
    )

    # Focal: a second representative address (x31) also presents all-zero on
    # both ports while reset remains asserted, showing the clearing is not
    # address-specific. Still no clock transition.
    second_addr = 0x1F
    dut.rs1_addr.value = second_addr
    dut.rs2_addr.value = second_addr
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data 0x00000000 for x{second_addr} while reset asserted, "
        f"observed {int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs2_data 0x00000000 for x{second_addr} while reset asserted, "
        f"observed {int(dut.rs2_data.value):08X}"
    )
