import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_regfile_bypass_f0(dut):
    """Smoke test: combinational write-to-read bypass on port 1 at address 0 (f0)."""
    # Drive every input to a known value (no clock edge is produced).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x01
    dut.raddr3.value = 0x02
    dut.we.value = 1
    dut.waddr.value = 0x00
    dut.wdata.value = 0xA55A3CC3

    await Timer(1, unit="ns")

    observed = int(dut.rdata1.value)
    assert observed == 0xA55A3CC3, (
        f"bypass at f0 on rdata1: expected 0xA55A3CC3, observed 0x{observed:08X}"
    )
