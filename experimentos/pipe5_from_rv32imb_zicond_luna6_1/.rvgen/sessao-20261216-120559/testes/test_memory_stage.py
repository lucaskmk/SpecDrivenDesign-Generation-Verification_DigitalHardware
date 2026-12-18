import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_signed_byte_load(dut):
    dut.valid.value = 1
    dut.is_load.value = 1
    dut.mem_write_in.value = 0
    dut.mem_width_in.value = 0x0
    dut.mem_addr_in.value = 0x00000001
    dut.store_data_in.value = 0x12345678
    dut.alu_result_in.value = 0xABCDEF01
    dut.instr_funct3.value = 0x0
    dut.data_read_data.value = 0x12348056

    await Timer(1, unit="ns")
    assert int(dut.load_result.value) == 0xFFFFFF80, "expected load_result 0xFFFFFF80, observed 0x%08X" % int(dut.load_result.value)
