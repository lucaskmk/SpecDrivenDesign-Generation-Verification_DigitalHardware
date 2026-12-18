import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_fs(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_valid.value = 0
    dut.csr_addr.value = 0x000
    dut.csr_funct3.value = 0x0
    dut.csr_source.value = 0x00000000
    dut.csr_source_is_zero.value = 1
    dut.csr_rd_is_zero.value = 0
    dut.csr_commit.value = 0
    dut.trap_valid.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_value.value = 0x00000000
    dut.mret_valid.value = 0
    dut.retire_valid.value = 0
    dut.fp_dirty.value = 0
    dut.retire_fp_flags.value = 0x00

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    observed = int(dut.fs.value)
    assert observed == 0x1, f"Expected fs=0x1 during reset, observed 0x{observed:X}"
