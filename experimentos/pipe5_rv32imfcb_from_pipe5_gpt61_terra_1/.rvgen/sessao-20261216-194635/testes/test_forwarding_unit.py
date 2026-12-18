import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_forwarding(dut):
    dut.id_index1.value = 0x00
    dut.id_index2.value = 0x00
    dut.id_index3.value = 0x00
    dut.ex_index1.value = 0x05
    dut.ex_index2.value = 0x00
    dut.ex_index3.value = 0x00

    dut.id_kind1.value = 0x0
    dut.id_kind2.value = 0x0
    dut.id_kind3.value = 0x0
    dut.ex_kind1.value = 0x1
    dut.ex_kind2.value = 0x0
    dut.ex_kind3.value = 0x0

    dut.id_data1.value = 0x00000000
    dut.id_data2.value = 0x00000000
    dut.id_data3.value = 0x00000000
    dut.ex_data1.value = 0x11223344
    dut.ex_data2.value = 0x00000000
    dut.ex_data3.value = 0x00000000

    dut.ex_mem_valid.value = 1
    dut.ex_mem_mem_read.value = 0
    dut.ex_mem_kind.value = 0x1
    dut.ex_mem_rd.value = 0x05
    dut.ex_mem_value.value = 0xA5B6C7D8

    dut.mem_wb_valid.value = 0
    dut.mem_wb_kind.value = 0x0
    dut.mem_wb_rd.value = 0x00
    dut.mem_wb_value.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.ex_operand1.value)
    expected = 0xA5B6C7D8
    assert observed == expected, (
        f"Expected EX operand 0x{expected:08X}, observed 0x{observed:08X}"
    )
