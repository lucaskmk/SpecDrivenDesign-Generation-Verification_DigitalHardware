import cocotb
from cocotb.triggers import Timer


# Destination register used by the support write and the focal check.
DEST_ADDR = 0x05

# Support value written by the qualified write (nonzero, not all-ones).
SUPPORT_VALUE = 0x9E3779B9

# Data presented with rd_we deasserted at the focal rising edge.
# It differs from the support value, so any capture would be visible.
FOCAL_DATA = 0x12345678


async def pulse_rising_then_falling_edge(dut):
    """Drive one rising edge of clk followed by a falling edge.

    The clock is driven manually because this module contains a single
    test that controls every input explicitly. Starts and ends with clk low.
    """
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")


async def restore_idle_write_inputs(dut):
    """Restore the write inputs to idle values with clk low, no edge applied."""
    dut.rd_we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")


async def sample_both_ports(dut, addr):
    """Drive both read addresses to addr, wait, and return (rs1, rs2) values."""
    dut.rs1_addr.value = addr
    dut.rs2_addr.value = addr
    await Timer(1, unit="ns")
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    return rs1_val, rs2_val


@cocotb.test()
async def test_regfile_write_enable_low_preserves_nonzero_register(dut):
    """With rst=0, a rising edge with rd_we=0 leaves a nonzero register
    unchanged on both read ports, even when rd_data differs."""

    # Initialize every input to a known binary value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = DEST_ADDR
    dut.rs2_addr.value = DEST_ADDR
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    # Reset is asserted: all registers read zero, asynchronously.
    rs1_val, rs2_val = await sample_both_ports(dut, DEST_ADDR)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000 while rst=1, "
        f"got rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )

    # Support: reset release with idle inputs and no rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    rs1_val, rs2_val = await sample_both_ports(dut, DEST_ADDR)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000 after reset "
        f"release with no edge, got rs1_data=0x{rs1_val:08X} and "
        f"rs2_data=0x{rs2_val:08X}"
    )

    # Support: one qualified write (rst=0, rd_we=1, nonzero rd_addr).
    dut.rd_addr.value = DEST_ADDR
    dut.rd_data.value = SUPPORT_VALUE
    dut.rd_we.value = 1
    await Timer(1, unit="ns")
    await pulse_rising_then_falling_edge(dut)

    # Restore idle inputs, then observe the support value on both ports.
    await restore_idle_write_inputs(dut)
    rs1_val, rs2_val = await sample_both_ports(dut, DEST_ADDR)
    assert rs1_val == SUPPORT_VALUE and rs2_val == SUPPORT_VALUE, (
        f"expected rs1_data=0x{SUPPORT_VALUE:08X} and rs2_data=0x{SUPPORT_VALUE:08X} "
        f"after support write, got rs1_data=0x{rs1_val:08X} and "
        f"rs2_data=0x{rs2_val:08X}"
    )

    # Focal: clk is low. Keep the same destination address, present different
    # data with rd_we deasserted, then apply one rising edge and one falling edge.
    assert int(dut.clk.value) == 0, "clk must be low before the focal stimulus"
    dut.rst.value = 0
    dut.rd_addr.value = DEST_ADDR
    dut.rd_data.value = FOCAL_DATA
    dut.rd_we.value = 0
    await Timer(1, unit="ns")
    await pulse_rising_then_falling_edge(dut)

    # Restore idle write inputs, then sample both ports at the same address.
    await restore_idle_write_inputs(dut)
    rs1_val, rs2_val = await sample_both_ports(dut, DEST_ADDR)
    assert rs1_val == SUPPORT_VALUE, (
        f"expected rs1_data=0x{SUPPORT_VALUE:08X} (support value) after rd_we=0 "
        f"edge, got rs1_data=0x{rs1_val:08X}"
    )
    assert rs2_val == SUPPORT_VALUE, (
        f"expected rs2_data=0x{SUPPORT_VALUE:08X} (support value) after rd_we=0 "
        f"edge, got rs2_data=0x{rs2_val:08X}"
    )
