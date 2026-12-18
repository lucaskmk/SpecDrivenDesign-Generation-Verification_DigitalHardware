import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

@cocotb.test()
async def test_write_enable_control(dut):
    clock = Clock(dut.clk, 10, units="ns")
    cocotb.start_soon(clock.start())

    dut.rst.value = 1
    dut.rs1.value = 0
    dut.rs2.value = 0
    dut.rd.value = 0
    dut.write_enable.value = 0
    dut.write_data.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    rd_idx = 0x05
    data_a = 0xAAAAAAAA
    data_b = 0x55555555

    dut.rs1.value = rd_idx
    dut.rs2.value = rd_idx
    dut.rd.value = rd_idx

    dut.write_enable.value = 0
    dut.write_data.value = data_a
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == 0x00000000, f"expected 0x00000000 got {int(dut.read_data1.value):08x}"
    assert int(dut.read_data2.value) == 0x00000000, f"expected 0x00000000 got {int(dut.read_data2.value):08x}"

    dut.write_enable.value = 1
    dut.write_data.value = data_a
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == data_a, f"expected {data_a:08x} got {int(dut.read_data1.value):08x}"
    assert int(dut.read_data2.value) == data_a, f"expected {data_a:08x} got {int(dut.read_data2.value):08x}"

    dut.write_enable.value = 0
    dut.write_data.value = data_b
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == data_a, f"expected {data_a:08x} got {int(dut.read_data1.value):08x}"
    assert int(dut.read_data2.value) == data_a, f"expected {data_a:08x} got {int(dut.read_data2.value):08x}"

    dut.write_enable.value = 1
    dut.write_data.value = data_b
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == data_b, f"expected {data_b:08x} got {int(dut.read_data1.value):08x}"
    assert int(dut.read_data2.value) == data_b, f"expected {data_b:08x} got {int(dut.read_data2.value):08x}"
