import cocotb
from cocotb.triggers import Timer


def _read_control_outputs(dut):
    return (
        int(dut.pc_en.value),
        int(dut.if_id_en.value),
        int(dut.if_id_flush.value),
        int(dut.id_ex_en.value),
        int(dut.id_ex_flush.value),
        int(dut.ex_mem_flush.value),
    )


def _assert_flush_enable_invariant(outputs, context):
    _, if_id_en, if_id_flush, id_ex_en, id_ex_flush, _ = outputs
    assert if_id_flush <= if_id_en, (
        f"IF/ID flush/enable invariant violated ({context}): "
        f"expected if_id_en=1 when if_id_flush=1, got if_id_en={if_id_en}, if_id_flush={if_id_flush}"
    )
    assert id_ex_flush <= id_ex_en, (
        f"ID/EX flush/enable invariant violated ({context}): "
        f"expected id_ex_en=1 when id_ex_flush=1, got id_ex_en={id_ex_en}, id_ex_flush={id_ex_flush}"
    )


@cocotb.test()
async def test_hazard_unit_ex_trap_flush(dut):
    """Verify precise EX trap flush outputs when transitioning ex_trap from inactive to active."""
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

    baseline_observed = _read_control_outputs(dut)
    baseline_expected = (1, 1, 0, 1, 0, 0)
    assert baseline_observed == baseline_expected, (
        f"Before ex_trap assertion, expected normal-advance outputs {baseline_expected}, "
        f"got {baseline_observed}"
    )
    _assert_flush_enable_invariant(baseline_observed, "before ex_trap assertion")

    dut.ex_trap.value = 1

    await Timer(1, unit="ns")

    trap_observed = _read_control_outputs(dut)
    trap_expected = (1, 1, 1, 1, 1, 1)
    assert trap_observed == trap_expected, (
        f"After ex_trap assertion, expected EX trap flush outputs {trap_expected}, "
        f"got {trap_observed}"
    )
    _assert_flush_enable_invariant(trap_observed, "after ex_trap assertion")
