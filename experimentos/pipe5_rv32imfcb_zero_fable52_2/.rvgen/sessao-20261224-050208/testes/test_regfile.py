import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_regfile_bypass_read_port1(dut):
    """Smoke test: with we=1 and waddr == raddr1 (non-zero), rdata1 returns wdata combinationally."""
    # Drive every input to a known value (no clock edge is needed for this combinational relation).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.raddr1.value = 0x05
    dut.raddr2.value = 0x00
    dut.we.value = 1
    dut.waddr.value = 0x05
    dut.wdata.value = 0xDEADBEEF

    await Timer(1, unit="ns")

    observed = int(dut.rdata1.value)
    assert observed == 0xDEADBEEF, (
        f"bypass on read port 1: expected rdata1=0xDEADBEEF, observed 0x{observed:08X}"
    )
