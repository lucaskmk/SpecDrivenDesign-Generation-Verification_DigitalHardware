import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_wb_to_id_operand1(dut):
    dut.id_rs1_index.value = 0x03
    dut.id_rs2_index.value = 0x04
    dut.id_rs1_data.value = 0x11111111
    dut.id_rs2_data.value = 0x22222222
    dut.ex_rs1_index.value = 0x05
    dut.ex_rs2_index.value = 0x06
    dut.ex_rs1_data.value = 0x33333333
    dut.ex_rs2_data.value = 0x44444444
    dut.ex_mem_valid.value = 0
    dut.ex_mem_reg_write.value = 0
    dut.ex_mem_mem_read.value = 0
    dut.ex_mem_rd.value = 0x07
    dut.ex_mem_value.value = 0x55555555
    dut.mem_wb_valid.value = 1
    dut.mem_wb_reg_write.value = 1
    dut.mem_wb_rd.value = 0x03
    dut.mem_wb_value.value = 0xA5A55A5A

    await Timer(1, unit="ns")
    observed = int(dut.id_operand1.value)
    assert observed == 0xA5A55A5A, (
        f"Expected 0xA5A55A5A, observed 0x{observed:08X}"
    )
