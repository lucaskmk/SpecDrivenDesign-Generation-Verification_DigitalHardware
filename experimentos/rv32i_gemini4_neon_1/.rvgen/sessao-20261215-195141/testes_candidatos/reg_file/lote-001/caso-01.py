import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_sync_write_rs1(dut):
    """Verify synchronous write to a writable register is observed verbatim on rs1_data."""
    target_reg = 0x05
    write_data = 0xA5C3961F

    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Establish a known cleared state via asynchronous active-high reset.
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Drive a full 32-bit write to a representative writable non-zero register.
    dut.we.value = 1
    dut.rd_addr.value = target_reg
    dut.rd_data.value = write_data

    # Qualify the synchronous write on a rising clock edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Select the written register on the first asynchronous read port.
    dut.we.value = 0
    dut.rs1_addr.value = target_reg
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == write_data, (
        f"Expected rs1_data=0x{write_data:08X} for register 0x{target_reg:02X} "
        f"after synchronous write, got 0x{observed:08X}"
    )
