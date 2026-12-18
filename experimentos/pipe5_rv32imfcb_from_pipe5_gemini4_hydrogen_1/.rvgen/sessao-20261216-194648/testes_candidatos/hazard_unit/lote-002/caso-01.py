import cocotb
from cocotb.triggers import Timer


def _read_outputs(dut):
    return (
        int(dut.pc_en.value),
        int(dut.if_id_en.value),
        int(dut.if_id_flush.value),
        int(dut.id_ex_en.value),
        int(dut.id_ex_flush.value),
        int(dut.ex_mem_flush.value),
    )


def _assert_flush_enable_invariant(outputs):
    _, if_id_en, if_id_flush, id_ex_en, id_ex_flush, _ = outputs
    assert if_id_flush <= if_id_en, (
        f"Flush-enable invariant violated for IF/ID: if_id_flush={if_id_flush}, if_id_en={if_id_en}"
    )
    assert id_ex_flush <= id_ex_en, (
        f"Flush-enable invariant violated for ID/EX: id_ex_flush={id_ex_flush}, id_ex_en={id_ex_en}"
    )


@cocotb.test()
async def test_hazard_unit_fpu_busy_stall(dut):
    """Verify combinational multicycle FPU busy stall freezes PC/IF_ID/ID_EX and flushes EX_MEM."""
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

    baseline_observed = _read_outputs(dut)
    baseline_expected = (1, 1, 0, 1, 0, 0)
    assert baseline_observed == baseline_expected, (
        f"Expected normal-advance baseline {baseline_expected}, got {baseline_observed}"
    )
    _assert_flush_enable_invariant(baseline_observed)

    dut.fpu_busy.value = 1

    await Timer(1, unit="ns")

    stall_observed = _read_outputs(dut)
    stall_expected = (0, 0, 0, 0, 0, 1)
    assert stall_observed == stall_expected, (
        f"Expected FPU busy stall outputs {stall_expected}, got {stall_observed}"
    )
    _assert_flush_enable_invariant(stall_observed)
