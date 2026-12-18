import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_unimplemented_csr_does_not_exist(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x344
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
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.csr_exists.value)
    assert observed == 0, f"Expected csr_exists=0 for 0x344, observed {observed}"
