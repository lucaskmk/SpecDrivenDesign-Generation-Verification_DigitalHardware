import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_write_to_x0_is_ignored(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xA5C37E19

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Establish known state with asynchronous reset.
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Request a nonzero write to x0 while reset is deasserted.
    await FallingEdge(dut.clk)
    dut.rd_we.value = 1
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xA5C37E19

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected x0 read to be 0x00000000 after a write request, "
        f"observed 0x{observed:08X}"
    )
