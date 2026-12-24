import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_bypass_smoke(dut):
    """A pending write is combinationally visible on a matching read port."""
    expected = 0xDEADBEEF

    # clk is held low: the bypass must not require a clock edge.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x00
    dut.we.value = 1
    dut.rd_addr.value = 0x05
    dut.rd_data.value = expected

    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == expected, (
        f"rs1_data bypass mismatch: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
