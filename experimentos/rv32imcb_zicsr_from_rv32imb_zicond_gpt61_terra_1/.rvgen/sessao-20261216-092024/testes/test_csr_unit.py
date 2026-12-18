import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_read_only_classification(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.csr_addr.value = 0xC00
    dut.csr_write_enable.value = 0
    dut.csr_write_data.value = 0x00000000
    dut.trap_enter.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_value.value = 0x00000000
    dut.mret.value = 0
    dut.retire.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    observed = int(dut.csr_read_only.value)
    assert observed == 1, f"Expected csr_read_only=1, observed {observed}"
