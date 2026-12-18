import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_x0_write_ignored(dut):
    """Verify an active synchronous write targeting register x0 (0x00) is ignored."""
    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Apply asynchronous active-high reset to establish a known cleared baseline.
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Release reset before attempting the synchronous write.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Drive an active synchronous write with non-zero data directed to register x0 (0x00).
    dut.we.value = 1
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert write enable and address register x0 (0x00) on read port one.
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected rs1_data=0x00000000 for register x0 (0x00) after active write "
        f"of 0xFFFFFFFF, got 0x{observed:08X}"
    )
