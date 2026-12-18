import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_wb_bypass_smoke(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x09
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.wb_forward_enable.value = 1
    dut.wb_forward_addr.value = 0x05
    dut.wb_forward_data.value = 0x12345678

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x12345678, 0x00000000), (
        f"expected rs1_data=0x12345678 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{observed[0]:08X} and rs2_data=0x{observed[1]:08X}"
    )
