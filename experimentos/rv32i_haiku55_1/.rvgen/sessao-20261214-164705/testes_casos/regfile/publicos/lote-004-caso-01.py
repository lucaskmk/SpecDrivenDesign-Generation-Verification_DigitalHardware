"""Standalone Cocotb module for entity `regfile`.

Focal behavior (single new case):
    With rst = '0' and rd_we = '1', a rising edge whose destination address is
    zero changes no register. Reads of address zero on both ports still return
    zero, and a previously written nonzero register keeps its value.

Support paths (not counted as newly covered):
    A: a qualified rising edge captures a nonzero value into x5, visible on both ports.
    B: the captured value is confirmed on both ports before the focal edge,
       with the idle write inputs restored first.
    C: address zero reads zero on both ports while storage holds nonzero values.

Only the public ports of `regfile` are driven or observed. The clock is driven
manually (rising edge then falling edge). No instructions are used, so no
RV32I assembly is required for this test.
"""

import cocotb
from cocotb.triggers import Timer


SUPPORT_REG = 0x05          # nonzero, non-x0 register written by the support path
SUPPORT_VALUE = 0xC3C3C3C3  # nonzero support value stored in SUPPORT_REG
FOCAL_DATA = 0x0F0F0F0F     # nonzero, differs from SUPPORT_VALUE
IDLE_DATA = 0x00000000
ZERO_ADDR = 0x00


def hex32(value):
    return f"0x{value:08X}"


async def settle():
    """Wait one nanosecond with no clock edge in between."""
    await Timer(1, unit="ns")


async def read_both(dut, rs1, rs2):
    """Set both read addresses, wait, and sample both asynchronous read ports."""
    dut.rs1_addr.value = rs1
    dut.rs2_addr.value = rs2
    await settle()
    return int(dut.rs1_data.value), int(dut.rs2_data.value)


async def drive_write_and_rise(dut, addr, data):
    """With clk low, present a qualified write and apply the rising edge.

    rd_we is left at '1' while clk is high, so no falling edge occurs with
    rd_we asserted. The caller must call restore_idle_and_fall afterwards.
    """
    dut.clk.value = 0
    dut.rd_addr.value = addr
    dut.rd_data.value = data
    dut.rd_we.value = 1
    await settle()
    dut.clk.value = 1
    await settle()


async def restore_idle_and_fall(dut):
    """Restore write inputs to idle while clk is high (no edge), then fall clk."""
    dut.rd_we.value = 0
    dut.rd_addr.value = ZERO_ADDR
    dut.rd_data.value = IDLE_DATA
    await settle()
    dut.clk.value = 0
    await settle()


@cocotb.test()
async def test_regfile_zero_dest_write_rejected(dut):
    """A qualified write to destination address 0 with nonzero data changes no register."""

    # Known state for every input before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = ZERO_ADDR
    dut.rs2_addr.value = ZERO_ADDR
    dut.rd_addr.value = ZERO_ADDR
    dut.rd_data.value = IDLE_DATA
    dut.rd_we.value = 0
    await settle()

    # Reset asserted with clk low: all registers read zero asynchronously.
    rs1, rs2 = await read_both(dut, SUPPORT_REG, SUPPORT_REG)
    assert rs1 == 0x00000000 and rs2 == 0x00000000, (
        f"expected 0x00000000 on both ports during reset, "
        f"got rs1={hex32(rs1)} rs2={hex32(rs2)}"
    )

    # Release reset with clk low and idle write inputs (no edge).
    dut.rst.value = 0
    await settle()

    # Support A: qualified rising edge captures a nonzero value into x5.
    await drive_write_and_rise(dut, SUPPORT_REG, SUPPORT_VALUE)
    await restore_idle_and_fall(dut)

    # Support B: the captured value is visible on both ports before the focal edge.
    rs1, rs2 = await read_both(dut, SUPPORT_REG, SUPPORT_REG)
    assert rs1 == SUPPORT_VALUE and rs2 == SUPPORT_VALUE, (
        f"support: expected {hex32(SUPPORT_VALUE)} on both ports for x{SUPPORT_REG}, "
        f"got rs1={hex32(rs1)} rs2={hex32(rs2)}"
    )

    # Support C: address zero reads zero while storage holds a nonzero value.
    rs1, rs2 = await read_both(dut, ZERO_ADDR, ZERO_ADDR)
    assert rs1 == 0x00000000 and rs2 == 0x00000000, (
        f"support: expected 0x00000000 on both ports for address 0, "
        f"got rs1={hex32(rs1)} rs2={hex32(rs2)}"
    )

    # Focal step: qualified rising edge with destination address zero and
    # nonzero data that differs from the stored value. rst stays '0'.
    await drive_write_and_rise(dut, ZERO_ADDR, FOCAL_DATA)
    # Return write inputs to idle while clk is high, then fall clk with idle inputs.
    await restore_idle_and_fall(dut)

    # Public observation 1: address zero reads zero on both ports, no further edge.
    rs1, rs2 = await read_both(dut, ZERO_ADDR, ZERO_ADDR)
    assert rs1 == 0x00000000 and rs2 == 0x00000000, (
        f"after zero-dest write: expected 0x00000000 on both ports for address 0, "
        f"got rs1={hex32(rs1)} rs2={hex32(rs2)}"
    )

    # Public observation 2: the previously stored register keeps its value on both ports.
    rs1, rs2 = await read_both(dut, SUPPORT_REG, SUPPORT_REG)
    assert rs1 == SUPPORT_VALUE and rs2 == SUPPORT_VALUE, (
        f"after zero-dest write: expected {hex32(SUPPORT_VALUE)} on both ports for "
        f"x{SUPPORT_REG}, got rs1={hex32(rs1)} rs2={hex32(rs2)}"
    )

    # Restore idle inputs at the end of the test (clk low, no edge).
    dut.rd_we.value = 0
    dut.rd_addr.value = ZERO_ADDR
    dut.rd_data.value = IDLE_DATA
    await settle()
