import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_write_to_x0_is_ignored(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xA5C37E19
    dut.rd_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await FallingEdge(dut.clk)
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xA5C37E19
    dut.rd_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        f"Expected rs1_data 0x00000000 after an enabled write to x0, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        f"Expected rs2_data 0x00000000 after an enabled write to x0, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )
