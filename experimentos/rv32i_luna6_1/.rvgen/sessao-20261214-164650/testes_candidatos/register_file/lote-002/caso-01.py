import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_independent_asynchronous_read_selection(dut):
    expected = 0x89ABCDEF

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x0
    dut.rs2_addr.value = 0x0
    dut.rd_addr.value = 0x0
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rd_addr.value = 0x7
    dut.rd_data.value = expected
    dut.rd_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rd_write.value = 0

    # Select x7 on rs1 while rs2 independently remains on x0.
    dut.rs1_addr.value = 0x7
    await Timer(1, unit="ns")
    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (expected, 0x00000000), (
        f"Expected (0x89ABCDEF, 0x00000000), observed "
        f"(0x{observed[0]:08X}, 0x{observed[1]:08X})"
    )

    # Change only rs1_addr; rs2_data must continue to reflect x0.
    dut.rs1_addr.value = 0x0
    await Timer(1, unit="ns")
    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x00000000, 0x00000000), (
        f"Expected (0x00000000, 0x00000000), observed "
        f"(0x{observed[0]:08X}, 0x{observed[1]:08X})"
    )

    # Change only rs2_addr; rs1_data must continue to reflect x0.
    dut.rs2_addr.value = 0x7
    await Timer(1, unit="ns")
    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (0x00000000, expected), (
        f"Expected (0x00000000, 0x89ABCDEF), observed "
        f"(0x{observed[0]:08X}, 0x{observed[1]:08X})"
    )
