import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_smoke(dut):
    dut.instr.value = 0x00510093  # ADDI x1, x2, 5
    dut.pc.value = 0x00001000
    dut.rs1_data.value = 0x00000007
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    assert int(dut.rd_data.value) == 0x0000000C, (
        "Expected ADDI result 0x0000000C, "
        f"observed 0x{int(dut.rd_data.value):08X}"
    )
