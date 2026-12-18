import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_synchronous_write_acceptance(dut):
    destination = 0x07
    pattern = 0xA56C39E2

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = destination
    dut.rs2_addr.value = destination
    dut.rd_addr.value = destination
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 before the pending write, observed 0x{observed:08X}"
    )

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    dut.rd_addr.value = destination
    dut.rd_data.value = pattern
    dut.rd_write.value = 1

    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 before the rising edge, observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == pattern, (
        f"Expected 0x{pattern:08X} after the synchronous update, "
        f"observed 0x{observed:08X}"
    )
