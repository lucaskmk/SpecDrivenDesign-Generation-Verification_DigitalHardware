import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_second_write_replaces_full_value(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value before any read.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.rst.value = 0

    # Asynchronous reset: assert without a clock edge, then deassert.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Representative nonzero destination: x5.
    dest = 0x05
    first_pattern = 0x12345678
    second_pattern = 0x9ABCDEF0

    # Support: initial enabled write establishes a prior value.
    dut.rd_addr.value = dest
    dut.rd_data.value = first_pattern
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Witness the prior value through an asynchronous read.
    dut.rd_write.value = 0
    dut.rs1_addr.value = dest
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == first_pattern, (
        f"expected rs1_data=0x{first_pattern:08X} after initial write to x{dest}, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )

    # Focal behavior: second enabled write to the same destination.
    dut.rd_addr.value = dest
    dut.rd_data.value = second_pattern
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After the second write, the read port must return the second full value.
    dut.rd_write.value = 0
    dut.rs1_addr.value = dest
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == second_pattern, (
        f"expected rs1_data=0x{second_pattern:08X} after second write to x{dest}, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
