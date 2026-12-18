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


def _drive_optional_inputs(dut):
    optional_zero_inputs = (
        "id_fs1_addr",
        "id_fs2_addr",
        "id_fs3_addr",
        "id_fp_rs1_addr",
        "id_fp_rs2_addr",
        "id_fp_rs3_addr",
        "id_ex_fd_addr",
        "id_ex_fp_rd_addr",
        "id_uses_fs1",
        "id_uses_fs2",
        "id_uses_fs3",
        "id_uses_fp_rs1",
        "id_uses_fp_rs2",
        "id_uses_fp_rs3",
        "id_ex_fp_mem_read",
        "id_ex_fp_load",
        "id_ex_flw",
        "id_ex_fp_reg_write",
        "id_ex_rd_is_fp",
        "id_ex_fp_rd",
        "fpu_busy",
        "fp_busy",
        "fdiv_busy",
        "fsqrt_busy",
        "fdiv_sqrt_busy",
        "fp_div_busy",
        "fp_sqrt_busy",
        "multicycle_busy",
        "id_is_csr",
        "id_csr",
        "id_csr_access",
        "id_csr_op",
        "id_csr_inst",
        "id_csr_valid",
        "id_ex_is_csr",
        "ex_mem_is_csr",
        "id_ex_csr_write",
        "ex_mem_csr_write",
        "id_ex_is_fp",
        "ex_mem_is_fp",
        "mem_wb_is_fp",
        "id_ex_fp_op",
        "ex_mem_fp_op",
        "csr_stall",
        "csr_hazard",
        "fp_hazard",
        "id_stall",
        "ex_stall",
        "mem_stall",
        "id_is_ecall",
        "id_is_ebreak",
        "id_is_mret",
        "id_illegal",
        "id_trap",
        "ex_trap",
        "mem_trap",
        "wb_trap",
        "trap",
        "trap_taken",
        "ex_trap_taken",
        "mem_trap_taken",
        "ex_mret",
        "mem_mret",
        "mret",
        "mret_taken",
        "mem_redirect",
        "wb_redirect",
        "redirect",
        "ex_mem_valid",
        "mem_wb_valid",
    )
    for port_name in optional_zero_inputs:
        if hasattr(dut, port_name):
            getattr(dut, port_name).value = 0

    for valid_name in ("id_valid", "id_ex_valid"):
        if hasattr(dut, valid_name):
            getattr(dut, valid_name).value = 1


@cocotb.test()
async def test_hazard_unit_load_use_rs1_stall(dut):
    """Verify load-use stall activation when ID/EX load rd matches IF/ID rs1."""
    # Support baseline: normal advance with OP-IMM semantics (id_uses_rs1=1,
    # id_uses_rs2=0), matching rs1/rd (0x05), distinct non-zero rs2 (0x0C),
    # and id_ex_mem_read = 0.
    _drive_optional_inputs(dut)
    dut.id_rs1_addr.value = 0x05
    dut.id_rs2_addr.value = 0x0C
    dut.id_uses_rs1.value = 1
    dut.id_uses_rs2.value = 0
    dut.id_ex_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x05
    dut.div_busy.value = 0
    dut.ex_redirect.value = 0

    await Timer(1, unit="ns")

    baseline_observed = _read_control_outputs(dut)
    baseline_expected = (1, 1, 0, 1, 0, 0)
    assert baseline_observed == baseline_expected, (
        "Normal-advance baseline mismatch before asserting id_ex_mem_read: "
        f"expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{baseline_expected}, got {baseline_observed}"
    )

    # Focal change: assert id_ex_mem_read = 1 while holding all other inputs constant.
    dut.id_ex_mem_read.value = 1

    await Timer(1, unit="ns")

    stall_observed = _read_control_outputs(dut)
    stall_expected = (0, 0, 0, 1, 1, 0)
    assert stall_observed == stall_expected, (
        "Load-use rs1 stall mismatch with id_ex_mem_read=1, id_uses_rs1=1, id_uses_rs2=0, "
        "id_rs1_addr=0x05, id_rs2_addr=0x0C, id_ex_rd_addr=0x05: "
        f"expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{stall_expected}, got {stall_observed}"
    )
