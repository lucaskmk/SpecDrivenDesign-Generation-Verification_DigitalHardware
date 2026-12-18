import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_x0_write_ignored(dut):
    """Verify that writing non-zero data to register 0x00 is ignored and rs1_data remains 0x00000000."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.reg_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    dut.reg_write.value = 1
    dut.rs1_addr.value = 0x00

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected rs1_data=0x00000000 after write attempt to register 0x00, "
        f"got 0x{observed:08X}"
    )
