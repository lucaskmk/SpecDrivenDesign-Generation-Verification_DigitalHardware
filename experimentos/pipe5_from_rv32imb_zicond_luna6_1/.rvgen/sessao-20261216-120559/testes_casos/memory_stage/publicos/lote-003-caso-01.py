import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_valid_non_load_routes_alu_result(dut):
    dut.valid.value = 1
    dut.is_load.value = 0
    dut.mem_write_in.value = 0
    dut.mem_width_in.value = 0x0
    dut.mem_addr_in.value = 0x00000123
    dut.store_data_in.value = 0x89ABCDEF
    dut.instr_funct3.value = 0x0
    dut.data_read_data.value = 0x76543210

    for alu_result in (0x00000000, 0x12345678, 0xFFFFFFFF):
        dut.alu_result_in.value = alu_result
        await Timer(1, unit="ns")
        observed = int(dut.load_result.value)
        assert observed == alu_result, (
            "expected load_result 0x%08X, observed 0x%08X"
            % (alu_result, observed)
        )
