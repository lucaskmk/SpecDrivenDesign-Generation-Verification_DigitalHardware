import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pending_write_does_not_forward(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x01
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x01
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.write_data.value = 0xA5A55A5A
    dut.write_enable.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected stored value 0x00000000 before the write edge, "
        f"observed 0x{observed:08X}"
    )
