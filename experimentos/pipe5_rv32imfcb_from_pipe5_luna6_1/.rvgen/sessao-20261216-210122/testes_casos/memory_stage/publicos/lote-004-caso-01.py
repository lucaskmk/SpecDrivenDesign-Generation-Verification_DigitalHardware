import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lw_returns_complete_read_word(dut):
    # LW uses funct3 0x2 and word width 0x2.
    dut.valid.value = 1
    dut.is_load.value = 1
    dut.mem_write_in.value = 0
    dut.mem_width_in.value = 0x2
    dut.mem_addr_in.value = 0x00000100
    dut.store_data_in.value = 0x00000000
    dut.alu_result_in.value = 0x00000000
    dut.instr_funct3.value = 0x2
    dut.data_read_data.value = 0x13A57BC9

    await Timer(1, unit="ns")
    observed = int(dut.load_result.value)
    assert observed == 0x13A57BC9, (
        "expected load_result 0x13A57BC9, observed 0x%08X" % observed
    )
