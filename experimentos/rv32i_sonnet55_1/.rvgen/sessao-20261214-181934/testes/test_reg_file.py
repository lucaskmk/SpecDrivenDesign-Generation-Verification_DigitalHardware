import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reg_file_reset_reads_zero(dut):
    """Smoke test: asserting rst forces both read ports to 0x00000000 with no clock edge."""
    # Drive every input to a known value (clk is held constant, no clock edge is applied)
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x1F
    dut.rs2_addr.value = 0x0F
    dut.rd_addr.value = 0x01
    dut.rd_data.value = 0xFFFFFFFF
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    # Assert asynchronous reset and wait only a short delay (no rising edge of clk)
    dut.rst.value = 1
    await Timer(1, unit="ns")

    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)

    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"Reset must force both read ports to zero immediately: "
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )
