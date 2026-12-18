"""Cocotb test for register_file: x0 is hardwired to zero.

Focal behavior: a synchronous write to rd_addr = 0 with we = 1 must not
change x0; reading rs1_addr = 0 and rs2_addr = 0 afterwards yields
0x00000000 on both read ports.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def _reset_dut(dut):
    """Drive every input to a known value and release the asynchronous reset."""
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.we.value = 0

    # rst is asynchronous: its effect must be immediate, no clock edge needed.
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")


@cocotb.test()
async def test_write_to_x0_leaves_x0_zero(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await _reset_dut(dut)

    # Single synchronous write to address 0 with a nonzero data value.
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    dut.we.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Read address 0 on both ports after the write commit.
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data=0x00000000 after writing 0xFFFFFFFF to x0, "
        f"got 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs2_data=0x00000000 after writing 0xFFFFFFFF to x0, "
        f"got 0x{int(dut.rs2_data.value):08X}"
    )
