import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

MASK32 = 0xFFFFFFFF
TARGET = 0x07


def ref_v(index):
    """Reference pattern V(i) = (i * 0x08040201) XOR 0x5A5A5A5A (mod 2^32)."""
    return ((index * 0x08040201) ^ 0x5A5A5A5A) & MASK32


def ref_w(index):
    """Second pattern W(i) = NOT V(i)."""
    return (~ref_v(index)) & MASK32


async def read_both(dut, addr1, addr2):
    """Asynchronous read: set both read addresses, settle, return both outputs."""
    dut.rs1_addr.value = addr1
    dut.rs2_addr.value = addr2
    await Timer(1, unit="ns")
    return int(dut.rs1_data.value), int(dut.rs2_data.value)


@cocotb.test()
async def test_regfile_we_low_suppresses_write(dut):
    """With we = 0, rising edges do not store rd_data into x7 or any other register."""
    v7 = ref_v(TARGET)
    w7 = ref_w(TARGET)

    # Drive every input to a known value before anything is read.
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = TARGET
    dut.rs2_addr.value = TARGET
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Reset pulse held across a rising edge, released at a falling edge.
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    rs1, rs2 = await read_both(dut, TARGET, TARGET)
    assert (rs1, rs2) == (0x00000000, 0x00000000), (
        "After reset, address 0x07 must read zero: "
        "expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
    )

    # Support: one qualifying write of V(7) to x7, driven away from the rising edge.
    await FallingEdge(dut.clk)
    dut.we.value = 1
    dut.rd_addr.value = TARGET
    dut.rd_data.value = v7
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Focal setup: at the falling edge, disable the write and present W(7).
    await FallingEdge(dut.clk)
    dut.we.value = 0
    dut.rd_addr.value = TARGET
    dut.rd_data.value = w7

    rs1, rs2 = await read_both(dut, TARGET, TARGET)
    assert (rs1, rs2) == (v7, v7), (
        "Before the we=0 edges, address 0x07 must hold V(7): "
        f"expected rs1_data=0x{v7:08X} and rs2_data=0x{v7:08X}, "
        f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
    )

    # Focal: two rising edges with we = 0, rd_addr = 7, rd_data = W(7), rst low.
    for edge in (0x1, 0x2):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        rs1 = int(dut.rs1_data.value)
        rs2 = int(dut.rs2_data.value)
        assert rs1 == v7, (
            f"After we=0 rising edge 0x{edge:X} with rd_addr=0x07, "
            f"rd_data=0x{w7:08X}: rs1_addr=0x07 expected rs1_data=0x{v7:08X}, "
            f"observed rs1_data=0x{rs1:08X}"
        )
        assert rs2 == v7, (
            f"After we=0 rising edge 0x{edge:X} with rd_addr=0x07, "
            f"rd_data=0x{w7:08X}: rs2_addr=0x07 expected rs2_data=0x{v7:08X}, "
            f"observed rs2_data=0x{rs2:08X}"
        )
        await FallingEdge(dut.clk)

    # Sweep every other address (including 0): the disabled write was not diverted.
    for addr in range(32):
        if addr == TARGET:
            continue
        rs1, rs2 = await read_both(dut, addr, addr)
        assert rs1 == 0x00000000, (
            f"Disabled write must not reach rs1_addr=0x{addr:02X}: "
            f"expected rs1_data=0x00000000, observed rs1_data=0x{rs1:08X}"
        )
        assert rs2 == 0x00000000, (
            f"Disabled write must not reach rs2_addr=0x{addr:02X}: "
            f"expected rs2_data=0x00000000, observed rs2_data=0x{rs2:08X}"
        )

    # x7 still holds V(7) after the sweep, during which we stayed 0.
    rs1, rs2 = await read_both(dut, TARGET, TARGET)
    assert (rs1, rs2) == (v7, v7), (
        "After the sweep with we=0, address 0x07 must still hold V(7): "
        f"expected rs1_data=0x{v7:08X} and rs2_data=0x{v7:08X}, "
        f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
    )
