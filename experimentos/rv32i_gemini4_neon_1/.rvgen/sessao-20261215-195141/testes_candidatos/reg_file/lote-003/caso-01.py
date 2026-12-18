import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_async_read_rs2_independent(dut):
    """Verify asynchronous read routing from rs2_addr to rs2_data independently of rs1_addr."""
    target_reg = 0x07
    cleared_reg = 0x03
    expected_value = 0x9A7B5C3D

    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Initialize all inputs and clear architectural state via asynchronous reset.
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Populate one writable non-zero register using a synchronous rising-edge write.
    dut.rs1_addr.value = cleared_reg
    dut.rs2_addr.value = cleared_reg
    dut.rd_addr.value = target_reg
    dut.rd_data.value = expected_value
    dut.we.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert write inputs, then select the populated register on rs2_addr
    # while keeping rs1_addr on the distinct cleared register without a clock edge.
    dut.we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rs1_addr.value = cleared_reg
    dut.rs2_addr.value = target_reg
    await Timer(1, unit="ns")

    rs2_observed = int(dut.rs2_data.value)
    assert rs2_observed == expected_value, (
        f"Expected rs2_data=0x{expected_value:08X} for rs2_addr=0x{target_reg:02X}, "
        f"got 0x{rs2_observed:08X}"
    )

    rs1_observed = int(dut.rs1_data.value)
    assert rs1_observed == 0x00000000, (
        f"Expected rs1_data=0x00000000 for cleared rs1_addr=0x{cleared_reg:02X}, "
        f"got 0x{rs1_observed:08X}"
    )
