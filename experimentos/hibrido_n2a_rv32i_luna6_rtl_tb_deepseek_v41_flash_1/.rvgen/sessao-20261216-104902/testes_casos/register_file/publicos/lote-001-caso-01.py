import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_disabled_write_retains_zero(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value before any observation.
    dut.rs1_addr.value = 0x05   # representative nonzero destination x5
    dut.rs2_addr.value = 0x00   # x0
    dut.rd_addr.value = 0x05    # x5
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.rst.value = 0

    # Asynchronous reset establishes the zero baseline for x5.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Baseline observation (support only, not the newly covered behavior).
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data=0x00000000 after reset for rs1_addr=0x05, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )

    # Present nonzero write data with the write enable inactive.
    dut.rd_addr.value = 0x05
    dut.rd_data.value = 0xDEADBEEF
    dut.rd_write.value = 0
    dut.rs1_addr.value = 0x05

    # Active edge with rd_write='0' must not modify the destination.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data=0x00000000 after disabled write to x5, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
