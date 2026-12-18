import cocotb
from cocotb.triggers import Timer

# Register address used for the nonzero read sample (x5).
NONZERO_ADDR = 0x05
# Register address used for the zero read sample (x0).
ZERO_ADDR = 0x00

# Idle write-port values (rd_we = '0', rd_addr = 0, rd_data = 0).
IDLE_RD_WE = 0
IDLE_RD_ADDR = 0x00
IDLE_RD_DATA = 0x00000000


def read_word(signal):
    """Return a fully known std_logic_vector output as an integer."""
    return int(signal.value)


def drive_idle_write_inputs(dut):
    """Drive the write port to its idle values. No edge is applied."""
    dut.rd_we.value = IDLE_RD_WE
    dut.rd_addr.value = IDLE_RD_ADDR
    dut.rd_data.value = IDLE_RD_DATA


@cocotb.test()
async def test_regfile_reset_release_reads_zero_without_clock_edge(dut):
    """Reset release with idle write inputs and no rising edge.

    Focal behavior: after rst returns to '0' with clk low and no rising edge,
    both read ports return zero at a nonzero address and at address zero.
    Support witness: asserting rst (clk low, idle writes) clears both read
    ports asynchronously. This support is not counted as newly covered.
    """
    # Initialize every input to a known value. No clock is started and clk
    # stays low for the whole test, so no rising edge can occur.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = NONZERO_ADDR
    dut.rs2_addr.value = NONZERO_ADDR
    drive_idle_write_inputs(dut)
    await Timer(1, unit="ns")

    # Support witness: with rst = '1' and clk low, both ports must read zero
    # at the nonzero address. This establishes the reset state before release.
    rs1_val = read_word(dut.rs1_data)
    rs2_val = read_word(dut.rs2_data)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000 while rst=1 "
        f"at address 0x{NONZERO_ADDR:02X}, got rs1_data=0x{rs1_val:08X} "
        f"and rs2_data=0x{rs2_val:08X}"
    )

    # Focal step: release rst with clk low, idle write inputs, and no rising
    # edge. This is the only input change before the nonzero-address sample.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Public observation 1: with rst = '0' and no clock edge, a nonzero
    # register address must read zero on both ports.
    rs1_val = read_word(dut.rs1_data)
    rs2_val = read_word(dut.rs2_data)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"after reset release without clock edge, expected rs1_data=0x00000000 "
        f"and rs2_data=0x00000000 at address 0x{NONZERO_ADDR:02X}, got "
        f"rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )

    # Single change per sample: move both read addresses to x0 with clk low.
    dut.rs1_addr.value = ZERO_ADDR
    dut.rs2_addr.value = ZERO_ADDR
    await Timer(1, unit="ns")

    # Public observation 2: with rst = '0' and no clock edge, address 0x00000
    # must read zero on both ports.
    rs1_val = read_word(dut.rs1_data)
    rs2_val = read_word(dut.rs2_data)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"after reset release without clock edge, expected rs1_data=0x00000000 "
        f"and rs2_data=0x00000000 at address 0x00000, got "
        f"rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )
