import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_read_ignores_pending_write(dut):
    """Reading x0 returns zero even while an enabled write targets x0."""
    pending = 0xDEADBEEF
    expected = 0x00000000

    # clk is held low and rst inactive: only combinational priority is observed.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.we.value = 1
    dut.rd_addr.value = 0x00
    dut.rd_data.value = pending

    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == expected, (
        f"rs1_data for x0 with pending write 0x{pending:08X} to x0: "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
