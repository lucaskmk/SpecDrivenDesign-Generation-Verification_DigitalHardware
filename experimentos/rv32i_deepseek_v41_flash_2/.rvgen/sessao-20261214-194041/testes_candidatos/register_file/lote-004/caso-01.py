import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

CLK_PERIOD_NS = 10


def v(a):
    """Distinct 32-bit reference value for register index a (0..31).

    Differs in all four byte lanes for every index, so any address aliasing,
    port swap, or byte-lane permutation is detectable.
    """
    return 0xDEADBEEF ^ ((a * 0x01010101) & 0xFFFFFFFF)


async def reset_dut(dut):
    """Asynchronous reset with every input driven to a known value."""
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.we.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")


async def commit_write(dut, addr, data):
    """Commit one synchronous write and leave we deasserted."""
    dut.rd_addr.value = addr
    dut.rd_data.value = data
    dut.we.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.we.value = 0
    await Timer(1, unit="ns")


@cocotb.test()
async def test_read_ports_are_independent(dut):
    # Single clock for the DUT; reads are asynchronous and need no edge.
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, unit="ns").start())

    await reset_dut(dut)

    addr_a = 5
    addr_b = 21
    val_a = v(addr_a)
    val_b = v(addr_b)
    assert val_a != val_b, (
        f"test setup requires distinguishable values, "
        f"got 0x{val_a:08X} and 0x{val_b:08X}"
    )

    # Support path: two committed writes establish the two register values.
    await commit_write(dut, addr_a, val_a)
    await commit_write(dut, addr_b, val_b)

    # Ordering 1: rs1 selects addr_a, rs2 selects addr_b.
    dut.rs1_addr.value = addr_a
    dut.rs2_addr.value = addr_b
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == val_a, (
        f"expected rs1_data=0x{val_a:08X} for rs1_addr=0x{addr_a:02X}, "
        f"got 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == val_b, (
        f"expected rs2_data=0x{val_b:08X} for rs2_addr=0x{addr_b:02X}, "
        f"got 0x{int(dut.rs2_data.value):08X}"
    )

    # Ordering 2: the two addresses are swapped between the ports.
    dut.rs1_addr.value = addr_b
    dut.rs2_addr.value = addr_a
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == val_b, (
        f"expected rs1_data=0x{val_b:08X} for rs1_addr=0x{addr_b:02X}, "
        f"got 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == val_a, (
        f"expected rs2_data=0x{val_a:08X} for rs2_addr=0x{addr_a:02X}, "
        f"got 0x{int(dut.rs2_data.value):08X}"
    )

    # Neither address may influence the other port: move rs1_addr back while
    # rs2_addr stays on addr_b, and rs2_data must remain val_b.
    dut.rs1_addr.value = addr_a
    dut.rs2_addr.value = addr_b
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == val_a, (
        f"expected rs1_data=0x{val_a:08X} after rs1_addr returned to "
        f"0x{addr_a:02X}, got 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == val_b, (
        f"expected rs2_data=0x{val_b:08X} to be unaffected by rs1_addr, "
        f"got 0x{int(dut.rs2_data.value):08X}"
    )
