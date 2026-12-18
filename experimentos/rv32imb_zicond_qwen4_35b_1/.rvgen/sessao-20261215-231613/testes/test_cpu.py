import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_forces_instr_addr_zero(dut):
    """Reset-to-output relation: with rst = '1' and NO rising edge of clk,
    instr_addr must read 0x00000000."""

    # Drive every declared input port to a known value first.
    # Ports of `cpu`: clk, rst, instr_addr(out), instr_data(in),
    # data_addr(out), data_write(out), data_width(out),
    # data_write_data(out), data_read_data(in).
    dut.clk.value = 0                 # held low: no clock edge is applied here
    dut.rst.value = 1                 # asynchronous reset asserted (active high)
    dut.instr_data.value = 0x00000000 # word presented at the reset vector
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset requires no clock edge; allow simulation time to settle.
    await Timer(10, unit="ns")

    # Expected: instr_addr = 0x00000000 while rst = '1'.
    # Observed value is reported in the failure message.
    assert int(dut.instr_addr.value) == 0x00000000, (
        "expected instr_addr = 0x00000000 during asynchronous reset with no "
        "clock edge, observed 0x{:08X}".format(int(dut.instr_addr.value))
    )
