import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def v(a):
    """Distinct 32-bit reference value per register index (all byte lanes differ)."""
    return (0xDEADBEEF ^ ((a * 0x01010101) & 0xFFFFFFFF)) & 0xFFFFFFFF


@cocotb.test()
async def test_we_low_blocks_write(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value, then apply asynchronous reset.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x09
    dut.rs2_addr.value = 0x09
    dut.rd_addr.value = 0x09
    dut.rd_data.value = 0x00000000
    dut.we.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Preload register 9 with a known value (we=1 commits at the rising edge).
    preload = v(9)
    dut.rd_addr.value = 0x09
    dut.rd_data.value = preload
    dut.we.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Confirm the preload committed before exercising the gating behavior.
    dut.rs1_addr.value = 0x09
    dut.rs2_addr.value = 0x09
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == preload, (
        f"preload: expected rs1_data=0x{preload:08X}, "
        f"got 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == preload, (
        f"preload: expected rs2_data=0x{preload:08X}, "
        f"got 0x{int(dut.rs2_data.value):08X}"
    )

    # Attempt a write to the same register with we=0 and different data.
    # rd_addr and rd_data are ignored while we=0.
    other = v(20)
    assert other != preload, "stimulus must use a different data value"
    dut.rd_addr.value = 0x09
    dut.rd_data.value = other
    dut.we.value = 0
    for _ in range(3):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Read back: the original preloaded value must survive the we=0 attempts.
    dut.rs1_addr.value = 0x09
    dut.rs2_addr.value = 0x09
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == preload, (
        f"we=0 must not commit: expected rs1_data=0x{preload:08X}, "
        f"got 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == preload, (
        f"we=0 must not commit: expected rs2_data=0x{preload:08X}, "
        f"got 0x{int(dut.rs2_data.value):08X}"
    )
