import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_bypass_suppression(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0xA5C37E19

    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.wb_forward_enable.value = 1
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x00000000, 0x00000000), (
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{observed[0]:08X} and "
        f"rs2_data=0x{observed[1]:08X}"
    )
