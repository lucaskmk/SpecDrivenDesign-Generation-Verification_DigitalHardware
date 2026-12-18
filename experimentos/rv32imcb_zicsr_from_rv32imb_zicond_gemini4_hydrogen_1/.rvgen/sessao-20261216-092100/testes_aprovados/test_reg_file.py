import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_reg_file_reset(dut):
    """Verify that active-high asynchronous reset clears rs1_data to 0x00000000."""
    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x02
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.reg_write.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected rs1_data=0x00000000 during reset, got 0x{observed:08X}"
    )
