import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_matching_wb_bypass_overrides_stored_read(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x0F
    dut.fs2_addr.value = 0x01
    dut.fs3_addr.value = 0x1F
    dut.fd_addr.value = 0x0F
    dut.fd_data.value = 0x01234567
    dut.fd_write.value = 0
    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0xFEDCBA98

    await Timer(1, unit="ns")
    assert int(dut.fs1_data.value) == 0x00000000, (
        "Expected reset value 0x00000000, "
        f"observed 0x{int(dut.fs1_data.value):08X}"
    )

    dut.rst.value = 0
    dut.fd_write.value = 1
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    dut.fd_write.value = 0
    await Timer(1, unit="ns")

    assert int(dut.fs1_data.value) == 0x01234567, (
        "Expected stored value 0x01234567 before forwarding, "
        f"observed 0x{int(dut.fs1_data.value):08X}"
    )

    dut.wb_forward_addr.value = 0x0F
    dut.wb_forward_data.value = 0xFEDCBA98
    dut.wb_forward_enable.value = 1
    await Timer(1, unit="ns")

    assert int(dut.fs1_data.value) == 0xFEDCBA98, (
        "Expected matching WB bypass value 0xFEDCBA98, "
        f"observed 0x{int(dut.fs1_data.value):08X}"
    )
