import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_nonzero_register_readback(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.rd_addr.value = 0x05
    dut.rd_data.value = 0xA53C7E91
    dut.rd_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0xA53C7E91, (
        f"Expected rs1_data=0xA53C7E91 after writing x5, "
        f"observed 0x{observed:08X}"
    )
