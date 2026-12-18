import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_regfile_write_capture_visible_on_read_ports(dut):
    """Focal behavior: a qualified rising edge (rst=0, rd_we=1, rd_addr!=0)
    captures the full 32-bit rd_data into the addressed register, and the
    stored value is visible on both read ports after that edge.

    Clock is driven manually (clk low between steps, one rising edge followed
    by one falling edge) so the edge sequence is deterministic.
    """
    DEST_ADDR = 0x0D          # x13: nonzero, not x0, not x31
    WRITE_VALUE = 0xA5C31E7B  # nonzero, mixed bits

    # ---- Support witness: initialize and establish all-zero state after reset release ----
    # Drive every input to a known value before anything else.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    # Release reset with clk low and no rising edge; write inputs stay idle.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # ---- Focal stimulus: qualified write with clk low ----
    dut.rd_addr.value = DEST_ADDR
    dut.rd_data.value = WRITE_VALUE
    dut.rd_we.value = 1
    await Timer(1, unit="ns")

    # One rising edge, then a falling edge.
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Restore write inputs to idle with clk low (no edge applied).
    dut.rd_we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # ---- Observation: read the same destination on both ports at one address ----
    dut.rs1_addr.value = DEST_ADDR
    dut.rs2_addr.value = DEST_ADDR
    await Timer(1, unit="ns")

    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)

    assert rs1_val == WRITE_VALUE, (
        f"expected rs1_data=0x{WRITE_VALUE:08X} for rs1_addr=0x{DEST_ADDR:02X} "
        f"after qualified rising edge, got rs1_data=0x{rs1_val:08X}"
    )
    assert rs2_val == WRITE_VALUE, (
        f"expected rs2_data=0x{WRITE_VALUE:08X} for rs2_addr=0x{DEST_ADDR:02X} "
        f"after qualified rising edge, got rs2_data=0x{rs2_val:08X}"
    )
