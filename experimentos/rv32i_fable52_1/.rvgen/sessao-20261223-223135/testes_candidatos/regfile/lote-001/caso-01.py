import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

MASK32 = 0xFFFFFFFF
WRITTEN_REG = 0x05


def reference_pattern(index):
    """Reference pattern V(i) = (i * 0x08040201) XOR 0x5A5A5A5A, modulo 2^32."""
    return ((index * 0x08040201) ^ 0x5A5A5A5A) & MASK32


@cocotb.test()
async def test_regfile_write_then_read_after_reset(dut):
    """One qualifying write of V(5) to x5 after reset reads back on both ports;
    every other register, including x0, reads 0x00000000."""
    written_value = reference_pattern(WRITTEN_REG)

    # Drive every input to a known value before anything is read.
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Reset pulse: held across a full cycle, released at a falling edge
    # (away from the rising edge), with write enable low.
    await Timer(1, unit="ns")
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present the qualifying write at the next falling edge.
    await FallingEdge(dut.clk)
    dut.we.value = 1
    dut.rd_addr.value = WRITTEN_REG
    dut.rd_data.value = written_value

    # Exactly one rising edge with write enable high.
    await RisingEdge(dut.clk)

    # Deassert write enable away from the rising edge.
    await FallingEdge(dut.clk)
    dut.we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Both read ports select the written register.
    dut.rs1_addr.value = WRITTEN_REG
    dut.rs2_addr.value = WRITTEN_REG
    await Timer(1, unit="ns")

    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)
    assert rs1 == written_value, (
        f"rs1_data mismatch at rs1_addr=0x{WRITTEN_REG:02X}: "
        f"expected 0x{written_value:08X}, observed 0x{rs1:08X}"
    )
    assert rs2 == written_value, (
        f"rs2_data mismatch at rs2_addr=0x{WRITTEN_REG:02X}: "
        f"expected 0x{written_value:08X}, observed 0x{rs2:08X}"
    )

    # Sweep the remaining registers, including x0: all must read zero.
    for addr in range(32):
        if addr == WRITTEN_REG:
            continue

        # Change read addresses away from the rising edge.
        await FallingEdge(dut.clk)
        dut.rs1_addr.value = addr
        dut.rs2_addr.value = addr
        await Timer(1, unit="ns")

        rs1 = int(dut.rs1_data.value)
        rs2 = int(dut.rs2_data.value)
        assert rs1 == 0x00000000, (
            f"rs1_data mismatch at rs1_addr=0x{addr:02X}: "
            f"expected 0x00000000, observed 0x{rs1:08X}"
        )
        assert rs2 == 0x00000000, (
            f"rs2_data mismatch at rs2_addr=0x{addr:02X}: "
            f"expected 0x00000000, observed 0x{rs2:08X}"
        )

    # The written register still reads back after the sweep on both ports.
    await FallingEdge(dut.clk)
    dut.rs1_addr.value = WRITTEN_REG
    dut.rs2_addr.value = WRITTEN_REG
    await Timer(1, unit="ns")

    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)
    assert rs1 == written_value, (
        f"rs1_data mismatch at rs1_addr=0x{WRITTEN_REG:02X} after sweep: "
        f"expected 0x{written_value:08X}, observed 0x{rs1:08X}"
    )
    assert rs2 == written_value, (
        f"rs2_data mismatch at rs2_addr=0x{WRITTEN_REG:02X} after sweep: "
        f"expected 0x{written_value:08X}, observed 0x{rs2:08X}"
    )
