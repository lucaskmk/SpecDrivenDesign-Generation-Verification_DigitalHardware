import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_result(dut):
    dut.rst.value = 0
    dut.pc.value = 0x00000000
    dut.instr.value = 0x00510093  # ADDI x1, x2, 5
    dut.rs1_data.value = 0x00000011
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.rd_data.value)
    expected = 0x00000016
    assert observed == expected, f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
