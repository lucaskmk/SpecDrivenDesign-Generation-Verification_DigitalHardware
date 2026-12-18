import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_enabled_write_to_x0_has_no_effect(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xA5A55A5A
    dut.rd_write.value = 1

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0, (
        f"Expected rs1_data=0x00000000 after an enabled write to x0, "
        f"observed 0x{observed:08X}"
    )
