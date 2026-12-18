import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_values_persist_after_deassertion(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x0F
    dut.fs3_addr.value = 0x1F
    dut.fd_addr.value = 0x00
    dut.fd_data.value = 0xA5A5A5A5
    dut.fd_write.value = 0
    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0x5A5A5A5A

    await Timer(1, unit="ns")
    dut.rst.value = 1
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = (
        int(dut.fs1_data.value),
        int(dut.fs2_data.value),
        int(dut.fs3_data.value),
    )
    assert observed == (0x00000000, 0x00000000, 0x00000000), (
        f"Expected reset-cleared values to persist after reset deassertion; "
        f"observed {observed!r}"
    )
