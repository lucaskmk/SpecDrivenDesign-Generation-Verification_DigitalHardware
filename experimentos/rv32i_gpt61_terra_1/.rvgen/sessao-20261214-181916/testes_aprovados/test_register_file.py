import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x02
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 during reset, observed 0x{observed:08X}"
    )
