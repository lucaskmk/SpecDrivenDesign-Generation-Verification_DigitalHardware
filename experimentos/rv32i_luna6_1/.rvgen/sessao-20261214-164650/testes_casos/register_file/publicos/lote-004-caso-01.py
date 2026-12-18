import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_write_requires_rising_edge(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x07
    dut.rs2_addr.value = 0x07
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Preload x7 and establish its value through both public read ports.
    dut.rd_data.value = 0x13579BDF
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x13579BDF, 0x13579BDF), (
        "Expected preload readback (0x13579BDF, 0x13579BDF), "
        f"observed ({observed[0]:#010x}, {observed[1]:#010x})"
    )

    # Change enabled write data during the low phase, before the next rising edge.
    await FallingEdge(dut.clk)
    dut.rd_data.value = 0x2468ACE0
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x13579BDF, 0x13579BDF), (
        "Expected x7 to remain 0x13579BDF before a rising edge, "
        f"observed ({observed[0]:#010x}, {observed[1]:#010x})"
    )

    dut.rd_write.value = 0
