import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_sync_write_commit_and_read_back(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value and assert asynchronous reset.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.we.value = 0

    # Asynchronous reset takes effect without a clock edge.
    await Timer(1, unit="ns")

    # Release reset; the register file now holds all zeros.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # One representative nonzero write address and a distinguishable
    # nonzero data value (V(10) = 0xDEADBEEF xor (10 * 0x01010101)).
    write_addr = 0x0A
    write_data = 0xD4A7B4E5

    # Present the write on the synchronous write port and select the same
    # register on the first read port.
    dut.rd_addr.value = write_addr
    dut.rd_data.value = write_data
    dut.we.value = 1
    dut.rs1_addr.value = write_addr
    dut.rs2_addr.value = 0x00

    # Commit the write at the rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert write enable and observe the committed value on the read port.
    dut.we.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == write_data, (
        f"expected rs1_data=0x{write_data:08X} after committing a write to "
        f"register 0x{write_addr:02X}, got 0x{observed:08X}"
    )
