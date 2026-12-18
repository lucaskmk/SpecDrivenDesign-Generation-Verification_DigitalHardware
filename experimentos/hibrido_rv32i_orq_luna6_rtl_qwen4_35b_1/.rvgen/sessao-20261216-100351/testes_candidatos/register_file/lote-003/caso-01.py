import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_disabled_write_preserves_x7(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x07
    dut.rs2_addr.value = 0x07
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0xA5A55A5A
    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x00000000, 0x00000000), (
        f"expected reset reads (0x00000000, 0x00000000), observed {observed}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x00000000, 0x00000000), (
        f"expected x7 reads to remain (0x00000000, 0x00000000) after a disabled "
        f"write of 0xA5A55A5A, observed {observed}"
    )
