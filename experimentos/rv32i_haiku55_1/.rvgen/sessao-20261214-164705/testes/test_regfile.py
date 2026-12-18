import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_regfile_async_reset_clears_read_ports(dut):
    """Smoke test: asserting rst clears both read ports asynchronously, with no clock edge."""
    # Drive every input to a known value before the observation.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x5
    dut.rs2_addr.value = 0x5
    dut.rd_addr.value = 0x0
    dut.rd_data.value = 0x00000000
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    # Reset-to-output relation: assert rst with clk low and no clock activity.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)

    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000 while rst=1, "
        f"got rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )
