import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_f0_bypass_smoke(dut):
    """Combinational bypass: fd_data reaches fs1_data when addresses match on f0."""
    expected = 0xDEADBEEF

    # Drive every input to a known value; clk is held low, so no write commits.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x00
    dut.fs3_addr.value = 0x00
    dut.fd_addr.value = 0x00
    dut.fd_data.value = expected
    dut.we.value = 1

    # Allow combinational settling before sampling the output.
    await Timer(1, unit="ns")

    observed = dut.fs1_data.value
    assert observed == expected, (
        f"f0 bypass on fs1_data: expected 0x{expected:08X}, observed {observed}"
    )
