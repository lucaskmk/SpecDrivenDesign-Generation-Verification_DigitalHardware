import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_visible_on_both_read_ports(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x7
    dut.rs2_addr.value = 0x7
    dut.rd_addr.value = 0x7
    dut.rd_data.value = 0x5A3C91E7
    dut.rd_write.value = 0

    Clock(dut.clk, 10, unit="ns").start()
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await FallingEdge(dut.clk)
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    expected = (0x5A3C91E7, 0x5A3C91E7)
    assert observed == expected, (
        f"Expected both read ports to return 0x5A3C91E7, "
        f"observed (0x{observed[0]:08X}, 0x{observed[1]:08X})"
    )
