import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_disabled_write_to_nonzero_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0F
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x0F
    dut.write_enable.value = 0
    dut.write_data.value = 0xA5A55A5A

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Before rising edge: expected 0x00000000, observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"After disabled write: expected 0x00000000, observed 0x{observed:08X}"
    )
