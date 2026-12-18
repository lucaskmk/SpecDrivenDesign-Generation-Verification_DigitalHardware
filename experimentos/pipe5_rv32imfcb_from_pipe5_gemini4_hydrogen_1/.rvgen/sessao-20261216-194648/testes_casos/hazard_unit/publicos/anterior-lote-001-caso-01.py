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


@cocotb.test()
async def test_hazard_unit_div_busy_stall(dut):
    """Verify div_busy stall freezes PC, IF/ID, and ID/EX and flushes EX/MEM when no redirect or load-use hazard is active."""
    # Establish normal-advance baseline with OP-IMM-like inputs (uses rs1 only) and non-matching registers
    dut.id_rs1_addr.value = 0x05
    dut.id_rs2_addr.value = 0x0C
    dut.id_uses_rs1.value = 1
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
    dut.id_ex_rd_addr.value = 0x17
    dut.ex_mem_valid.value = 0
    dut.div_busy.value = 0
    dut.fpu_busy.value = 0
    dut.ex_redirect.value = 0
    dut.ex_trap.value = 0

    await Timer(1, unit="ns")

    baseline_observed = _read_control_outputs(dut)
    baseline_expected = (1, 1, 0, 1, 0, 0)
    assert baseline_observed == baseline_expected, (
        f"Baseline normal-advance mismatch before div_busy assertion: "
        f"expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{baseline_expected}, got {baseline_observed}"
    )

    # Single-factor stimulus: assert div_busy high
    dut.div_busy.value = 1

    await Timer(1, unit="ns")

    observed = _read_control_outputs(dut)
    expected = (0, 0, 0, 0, 0, 1)
    assert observed == expected, (
        f"div_busy stall mismatch: expected "
        f"(pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{expected}, got {observed}"
    )
