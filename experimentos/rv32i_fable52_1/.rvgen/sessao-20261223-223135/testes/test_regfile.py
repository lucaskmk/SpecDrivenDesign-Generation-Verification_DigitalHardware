import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_regfile_async_reset_reads_zero(dut):
    """Smoke test: while rst = 1, both read ports show 0x00000000 with no clock edge."""
    # Drive every input to a known value; clk is held low (no rising edge).
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x1F
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Asynchronous reset: only combinational settling time is needed.
    await Timer(1, unit="ns")

    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)

    assert (rs1, rs2) == (0x00000000, 0x00000000), (
        "Reset must clear read outputs with rs1_addr=0x05, rs2_addr=0x1F: "
        "expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
    )
