import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

MASK32 = 0xFFFFFFFF
CLK_PERIOD_NS = 10
SETTLE_NS = 1


def ref_pattern(index):
    """Reference pattern V(i) = (i * 0x08040201) XOR 0x5A5A5A5A (mod 2^32)."""
    return ((index * 0x08040201) ^ 0x5A5A5A5A) & MASK32


async def check_read_ports(dut, rs1_addr, rs2_addr, expected, context):
    """Select the read addresses, wait for settling and compare both outputs."""
    dut.rs1_addr.value = rs1_addr
    dut.rs2_addr.value = rs2_addr
    await Timer(SETTLE_NS, unit="ns")

    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)

    assert rs1 == expected, (
        f"{context}: rs1_addr=0x{rs1_addr:02X} "
        f"expected rs1_data=0x{expected:08X}, observed rs1_data=0x{rs1:08X}"
    )
    assert rs2 == expected, (
        f"{context}: rs2_addr=0x{rs2_addr:02X} "
        f"expected rs2_data=0x{expected:08X}, observed rs2_data=0x{rs2:08X}"
    )


@cocotb.test()
async def test_regfile_write_to_x0_is_discarded(dut):
    """An enabled write with rd_addr = 0 stores nothing and reaches no other register."""
    # Drive every input to a known value before the first read; reset asserted.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Single clock for this DUT.
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, unit="ns").start())

    # Asynchronous reset: establish the all-zero baseline.
    await Timer(SETTLE_NS, unit="ns")
    await check_read_ports(dut, 0x00, 0x00, 0x00000000, "During reset")

    # Release reset away from the rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(SETTLE_NS, unit="ns")
    await check_read_ports(dut, 0x00, 0x00, 0x00000000, "After reset release")

    # Two enabled write attempts on register zero with distinct non-zero data.
    write_values = [0xFFFFFFFF, ref_pattern(3)]
    assert write_values[0] != write_values[1], (
        f"Test data must differ: expected distinct values, observed "
        f"0x{write_values[0]:08X} and 0x{write_values[1]:08X}"
    )

    for data in write_values:
        # Drive the write away from the rising edge.
        await FallingEdge(dut.clk)
        dut.we.value = 1
        dut.rd_addr.value = 0x00
        dut.rd_data.value = data

        await check_read_ports(
            dut, 0x00, 0x00, 0x00000000,
            f"Before rising edge, we=1 rd_addr=0x00 rd_data=0x{data:08X}",
        )

        await RisingEdge(dut.clk)

        await check_read_ports(
            dut, 0x00, 0x00, 0x00000000,
            f"After rising edge, we=1 rd_addr=0x00 rd_data=0x{data:08X}",
        )

    # Disable the write away from the rising edge.
    await FallingEdge(dut.clk)
    dut.we.value = 0
    await Timer(SETTLE_NS, unit="ns")

    # Sweep both read ports over every index: the write was not diverted.
    for index in range(32):
        await check_read_ports(
            dut, index, index, 0x00000000,
            "Sweep after discarded writes to register zero",
        )
