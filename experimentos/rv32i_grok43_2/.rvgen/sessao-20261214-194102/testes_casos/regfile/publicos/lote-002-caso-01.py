import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_reset_precedence_over_write(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1.value = 0
    dut.rs2.value = 0
    dut.rd.value = 0
    dut.write_enable.value = 0
    dut.write_data.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000

    dut.rs1.value = 1
    dut.rs2.value = 31
    dut.rd.value = 5
    dut.write_enable.value = 1
    dut.write_data.value = 0xDEADBEEF
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000

    for _ in range(3):
        dut.clk.value = 1
        await Timer(1, unit="ns")
        assert int(dut.read_data1.value) == 0x00000000
        assert int(dut.read_data2.value) == 0x00000000
        dut.clk.value = 0
        await Timer(1, unit="ns")
        assert int(dut.read_data1.value) == 0x00000000
        assert int(dut.read_data2.value) == 0x00000000

    dut.rs1.value = 0
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000
