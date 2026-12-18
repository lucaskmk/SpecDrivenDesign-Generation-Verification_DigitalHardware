import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rs2_reads_stored_nonzero_value(dut):
    register = 0x0F
    value = 0xA5C39E71

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = register
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x00
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected rs1_data 0x00000000 after reset, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    dut.rd_index.value = register
    dut.write_data.value = value
    dut.write_enable.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == value, (
        f"Expected rs1_data 0x{value:08X} after write, observed 0x{observed:08X}"
    )

    dut.write_enable.value = 0
    dut.rs1_index.value = 0x00
    dut.rs2_index.value = register
    await Timer(1, unit="ns")

    observed = int(dut.rs2_data.value)
    assert observed == value, (
        f"Expected rs2_data 0x{value:08X}, observed 0x{observed:08X}"
    )
