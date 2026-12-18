import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_synchronous_write_to_nonzero_register(dut):
    """A write to a nonzero register takes effect on a rising clock edge and is
    then visible through the asynchronous read port."""
    # One clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous active-high reset: drive all inputs, assert reset, wait a
    # little simulation time, then deassert without a clock edge.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Representative nonzero destination register and a distinguishable value.
    write_value = 0xDEADBEEF
    dut.rd_addr.value = 0x05
    dut.rd_data.value = write_value
    dut.rd_write.value = 1

    # The write commits only on a rising clock edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Asynchronous read of the written register: no clock edge needed.
    dut.rd_write.value = 0
    dut.rs1_addr.value = 0x05
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == write_value, (
        "expected rs1_data = 0x%08X after writing 0x%08X to x5, observed 0x%08X"
        % (write_value, write_value, observed)
    )
