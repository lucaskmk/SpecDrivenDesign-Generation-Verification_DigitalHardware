import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rising_edge_write_is_retained(dut):
    """A write committed at a rising edge stays readable after we is deasserted."""
    register = 0x0A
    expected = 0xA50A0A0A

    # Support: drive every input to a defined value and apply reset, clk low.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rs1_addr.value = register
    dut.rs2_addr.value = 0x00
    await Timer(5, unit="ns")

    # Support: release reset well away from any clock edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Present the qualifying write while clk is low, with setup time.
    dut.rd_addr.value = register
    dut.rd_data.value = expected
    dut.we.value = 1
    await Timer(5, unit="ns")

    # The only rising edge in this test; all other inputs remain stable.
    dut.clk.value = 1
    await Timer(2, unit="ns")

    # Remove the bypass while clk is still high, so only the rising edge
    # can have committed the value.
    dut.we.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == expected, (
        f"x{register} stored value mismatch after rising edge with we=0: "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

    # Leave the clock at its idle level with no write pending.
    dut.clk.value = 0
    await Timer(1, unit="ns")
