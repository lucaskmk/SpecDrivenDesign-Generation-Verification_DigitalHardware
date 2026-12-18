import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_result(dut):
    dut.instr.value = (0x007 << 20) | (0x03 << 15) | (0x05 << 7) | 0x13
    dut.pc.value = 0x00001000
    dut.valid.value = 1
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x87654321
    dut.div_result.value = 0xDEADBEEF

    await Timer(1, unit="ns")

    actual = int(dut.result.value)
    assert actual == 0x1234567F, f"expected 0x1234567F, observed {actual:#010x}"
