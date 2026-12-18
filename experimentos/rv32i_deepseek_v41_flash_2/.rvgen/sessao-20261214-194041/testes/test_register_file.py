import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_forces_zero_read(dut):
    # Single clock for the DUT; reset is asynchronous so no edge is required.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x1F
    dut.rs2_addr.value = 0x1F
    dut.rd_addr.value = 0x1F
    dut.rd_data.value = 0xFFFFFFFF
    dut.we.value = 1

    # Asynchronous reset: effect must be immediate, no clock edge needed.
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data=0x00000000 while rst=1, "
        f"got 0x{int(dut.rs1_data.value):08X}"
    )
