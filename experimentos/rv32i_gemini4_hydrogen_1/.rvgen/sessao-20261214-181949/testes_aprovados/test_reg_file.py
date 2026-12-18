import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reg_file_reset_output(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x02
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected rs1_data=0x00000000 during asynchronous reset, got 0x{observed:08X}"
    )
