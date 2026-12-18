import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_reads_zero(dut):
    """Smoke test: hardwired-zero x0 must read as zero on port 1."""
    # One clock for the DUT (unused by this purely asynchronous check).
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value.
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00  # x0
    dut.rs2_addr.value = 0x00  # x0
    dut.rd_addr.value = 0x00   # x0
    dut.rd_data.value = 0xFFFFFFFF
    dut.rd_write.value = 0

    # Asynchronous read: no clock edge required.
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 for x0, observed 0x%08X"
        % int(dut.rs1_data.value)
    )
