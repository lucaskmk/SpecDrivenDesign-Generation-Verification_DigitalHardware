import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_hazard_unit_normal_advance(dut):
    """Verify combinational normal-advance control outputs when no hazard, stall, redirect, or trap is active."""
    dut.id_rs1_addr.value = 0x00
    dut.id_rs2_addr.value = 0x00
    dut.id_uses_rs1.value = 0
    dut.id_uses_rs2.value = 0
    dut.id_fs1_addr.value = 0x00
    dut.id_fs2_addr.value = 0x00
    dut.id_fs3_addr.value = 0x00
    dut.id_uses_fs1.value = 0
    dut.id_uses_fs2.value = 0
    dut.id_uses_fs3.value = 0
    dut.id_is_csr_or_mret.value = 0
    dut.id_ex_valid.value = 0
    dut.id_ex_mem_read.value = 0
    dut.id_ex_fp_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x00
    dut.ex_mem_valid.value = 0
    dut.div_busy.value = 0
    dut.fpu_busy.value = 0
    dut.ex_redirect.value = 0
    dut.ex_trap.value = 0

    await Timer(1, unit="ns")

    observed = (
        int(dut.pc_en.value),
        int(dut.if_id_en.value),
        int(dut.if_id_flush.value),
        int(dut.id_ex_en.value),
        int(dut.id_ex_flush.value),
        int(dut.ex_mem_flush.value),
    )
    expected = (1, 1, 0, 1, 0, 0)
    assert observed == expected, f"Expected normal-advance outputs {expected}, got {observed}"
