import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_f0_is_writable(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0
    dut.rs2_index.value = 0x0
    dut.rs3_index.value = 0x0
    dut.rd_index.value = 0x0
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    model = [0x00000000] * 32
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.write_enable.value = 1
    dut.write_data.value = 0x12345678
    await RisingEdge(dut.clk)
    model[0] = 0x12345678
    await Timer(1, unit="ns")

    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == model[0], (
        f"Expected f0 to read 0x{model[0]:08X}, observed 0x{observed:08X}"
    )
