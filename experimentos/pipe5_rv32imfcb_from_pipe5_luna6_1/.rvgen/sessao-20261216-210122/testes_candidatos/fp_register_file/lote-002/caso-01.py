import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_register_write_takes_effect_on_rising_edge(dut):
    dut.clk.value = 0
    dut.rst.value = 1

    dut.fs1_addr.value = 0x0B
    dut.fs2_addr.value = 0x00
    dut.fs3_addr.value = 0x00

    dut.fd_addr.value = 0x0B
    dut.fd_data.value = 0xFEDCBA98
    dut.fd_write.value = 0

    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0x00000000

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.fd_write.value = 1
    await Timer(1, unit="ns")
    assert int(dut.fs1_data.value) == 0x00000000, (
        "Expected the selected register to retain its reset-cleared value "
        "before the rising write edge"
    )

    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.fs1_data.value) == 0xFEDCBA98, (
        "Expected the selected register to return the exact written value "
        "after the rising clock edge"
    )
