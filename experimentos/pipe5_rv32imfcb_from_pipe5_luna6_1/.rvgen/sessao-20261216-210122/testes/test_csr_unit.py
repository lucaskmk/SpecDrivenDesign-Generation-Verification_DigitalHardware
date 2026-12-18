import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csr_unit_reset_fs_enabled(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr.value = 0x00000000
    dut.pc.value = 0x00000000
    dut.valid.value = 0
    dut.rs1_data.value = 0x00000000
    dut.csr_commit.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x0
    dut.fp_state_dirty.value = 0
    dut.external_exception_valid.value = 0
    dut.external_exception_cause.value = 0x00000000
    dut.external_exception_tval.value = 0x00000000
    dut.retire_valid.value = 0

    await Timer(1, unit="ns")

    assert int(dut.fs_enabled.value) == 1, "Expected fs_enabled=1 after reset"
