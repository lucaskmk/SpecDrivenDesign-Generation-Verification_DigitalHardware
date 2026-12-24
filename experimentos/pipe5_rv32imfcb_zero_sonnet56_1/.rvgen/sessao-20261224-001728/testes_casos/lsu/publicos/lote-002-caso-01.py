import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_data_width_follows_mem_funct3_size(dut):
    """data_width reports the access size in mem_funct3 bits 1:0."""
    mem_funct3 = 0x1  # SH: halfword size on the MEM side
    ex_funct3 = 0x2  # word size on the EX side, differs from the MEM side
    expected_width = mem_funct3 & 0x3

    dut.ex_funct3.value = ex_funct3
    dut.ex_addr_lo.value = 0x0
    dut.mem_funct3.value = mem_funct3
    dut.mem_addr_lo.value = 0x2
    dut.mem_store_value.value = 0x44332211
    dut.data_read_data.value = 0xF4E3D2C1

    await Timer(1, unit="ns")

    observed = dut.data_width.value
    assert observed.is_resolvable, (
        f"data_width: expected a fully binary value, observed {observed}"
    )
    assert int(observed) == expected_width, (
        f"data_width: expected 0x{expected_width:X} from mem_funct3 "
        f"0x{mem_funct3:X}, observed 0x{int(observed):X}"
    )
