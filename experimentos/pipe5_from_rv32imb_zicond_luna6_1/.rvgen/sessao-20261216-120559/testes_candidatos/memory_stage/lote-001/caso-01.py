import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_invalid_suppresses_memory_outputs(dut):
    dut.valid.value = 0
    dut.is_load.value = 0
    dut.mem_write_in.value = 1
    dut.mem_width_in.value = 0x2
    dut.mem_addr_in.value = 0x12345678
    dut.store_data_in.value = 0x89ABCDEF
    dut.alu_result_in.value = 0x76543210
    dut.instr_funct3.value = 0x2
    dut.data_read_data.value = 0xFEDCBA98

    await Timer(1, unit="ns")

    assert int(dut.data_addr.value) == 0x00000000, (
        "expected data_addr 0x00000000, observed 0x%08X"
        % int(dut.data_addr.value)
    )
    assert int(dut.data_width.value) == 0x0, (
        "expected data_width 0x0, observed 0x%X" % int(dut.data_width.value)
    )
    assert int(dut.data_write_data.value) == 0x00000000, (
        "expected data_write_data 0x00000000, observed 0x%08X"
        % int(dut.data_write_data.value)
    )
    assert int(dut.load_result.value) == 0x00000000, (
        "expected load_result 0x00000000, observed 0x%08X"
        % int(dut.load_result.value)
    )
    assert int(dut.data_write.value) == 0, (
        "expected data_write 0, observed %d" % int(dut.data_write.value)
    )
