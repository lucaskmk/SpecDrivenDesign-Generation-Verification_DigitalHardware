import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_csrrs_read_with_rd_zero(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_valid.value = 1
    dut.csr_addr.value = 0x300
    dut.csr_funct3.value = 0x2
    dut.csr_source.value = 0x00000000
    dut.csr_source_is_zero.value = 1
    dut.csr_rd_is_zero.value = 1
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
    dut.rst.value = 0
    await Timer(1, unit="ns")

    illegal = int(dut.csr_illegal.value)
    assert illegal == 0, f"Expected csr_illegal=0, observed {illegal}"

    read_data = int(dut.csr_read_data.value)
    assert read_data == 0x00003800, (
        f"Expected csr_read_data=0x00003800, observed 0x{read_data:08X}"
    )
