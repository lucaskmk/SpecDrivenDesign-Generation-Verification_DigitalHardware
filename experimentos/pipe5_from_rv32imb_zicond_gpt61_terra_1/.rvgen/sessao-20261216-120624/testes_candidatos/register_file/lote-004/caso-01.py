import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_both_ports_read_same_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0F
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x0F
    dut.write_enable.value = 0
    dut.write_data.value = 0xA5C37E19

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.write_enable.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.write_enable.value = 0
    dut.rs2_index.value = 0x0F
    await Timer(1, unit="ns")

    expected = 0xA5C37E19
    observed_rs1 = int(dut.rs1_data.value)
    observed_rs2 = int(dut.rs2_data.value)
    assert observed_rs1 == expected, (
        f"rs1_data: expected 0x{expected:08X}, observed 0x{observed_rs1:08X}"
    )
    assert observed_rs2 == expected, (
        f"rs2_data: expected 0x{expected:08X}, observed 0x{observed_rs2:08X}"
    )
