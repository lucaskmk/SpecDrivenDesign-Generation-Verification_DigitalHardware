import cocotb
from cocotb.triggers import Timer


async def settle():
    """Wait a nonzero delay so that combinational outputs are stable."""
    await Timer(1, unit="ns")


@cocotb.test()
async def test_enabled_write_is_committed_and_read_on_port1(dut):
    """An enabled write to a nonzero register is readable after the rising edge."""
    register = 0x05
    written = 0x051A8545

    # Drive every input to a known value and establish a known state by reset.
    dut.clk.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = register
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rst.value = 1
    await settle()

    # Release reset while the clock is low.
    dut.rst.value = 0
    await settle()

    # Present one enabled write, stable before the rising edge.
    dut.we.value = 1
    dut.rd_addr.value = register
    dut.rd_data.value = written
    await settle()

    dut.clk.value = 1
    await settle()

    # Remove the write request so the read reflects only the stored value.
    dut.we.value = 0
    dut.rd_data.value = 0x00000000
    await settle()

    dut.clk.value = 0
    await settle()

    observed = dut.rs1_data.value
    assert observed.is_resolvable, (
        f"rs1_data after writing x{register}: expected 0x{written:08X}, "
        f"observed unresolved value {observed}"
    )
    assert int(observed) == written, (
        f"rs1_data after writing x{register}: expected 0x{written:08X}, "
        f"observed 0x{int(observed):08X}"
    )
