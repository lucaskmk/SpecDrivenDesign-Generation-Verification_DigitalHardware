import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_falling_edge_does_not_write(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0F
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x0F
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Reset: expected 0x00000000, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.write_enable.value = 1
    dut.write_data.value = 0xA5A55A5A
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Before falling edge: expected 0x00000000, observed 0x{observed:08X}"
    )

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"After falling edge: expected 0x00000000, observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0xA5A55A5A, (
        f"After rising edge: expected 0xA5A55A5A, observed 0x{observed:08X}"
    )
