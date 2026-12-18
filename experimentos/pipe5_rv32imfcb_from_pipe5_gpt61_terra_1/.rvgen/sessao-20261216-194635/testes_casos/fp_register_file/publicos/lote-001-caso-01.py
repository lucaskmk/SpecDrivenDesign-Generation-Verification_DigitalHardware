import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_interior_register(dut):
    model = [0x00000000] * 32
    index = 0x0D
    value = 0xA5C39E71

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = index
    dut.rs2_index.value = 0x0
    dut.rs3_index.value = 0x0
    dut.rd_index.value = index
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.write_enable.value = 1
    dut.write_data.value = value
    await RisingEdge(dut.clk)
    model[index] = value

    await Timer(1, unit="ns")
    dut.write_data.value = 0x00000000
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == model[index], (
        f"Expected 0x{model[index]:08X}, observed 0x{observed:08X}"
    )
