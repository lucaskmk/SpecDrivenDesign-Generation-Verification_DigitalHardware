import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_valid_memory_address_pass_through(dut):
    # Use the LB selector (funct3 0x0), corresponding to the legal source
    # instruction: lb x1, 0(x2). The address differs from the signed-byte-load
    # witness in both its high bits and its low address bits.
    dut.valid.value = 1
    dut.is_load.value = 1
    dut.mem_write_in.value = 0
    dut.mem_width_in.value = 0x0
    dut.mem_addr_in.value = 0x123456A2
    dut.store_data_in.value = 0x89ABCDEF
    dut.alu_result_in.value = 0x76543210
    dut.instr_funct3.value = 0x0
    dut.data_read_data.value = 0x12348056

    await Timer(1, unit="ns")
    observed = int(dut.data_addr.value)
    assert observed == 0x123456A2, (
        "expected data_addr 0x123456A2, observed 0x%08X" % observed
    )
