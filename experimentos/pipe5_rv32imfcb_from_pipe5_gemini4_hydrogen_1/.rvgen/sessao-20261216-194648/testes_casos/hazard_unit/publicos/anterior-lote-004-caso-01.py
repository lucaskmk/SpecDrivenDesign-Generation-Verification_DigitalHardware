import cocotb
from cocotb.triggers import Timer


def _drive_if_present(dut, port_name, value):
    try:
        handle = getattr(dut, port_name)
    except AttributeError:
        return
    handle.value = value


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
async def test_hazard_unit_load_use_rs2_store(dut):
    """Verify load-use stall outputs when id_ex_rd_addr matches id_rs2_addr on a two-source STORE."""
    # Two-source integer STORE in ID (rs1=0x05, rs2=0x0C, both used)
    dut.id_rs1_addr.value = 0x05
    dut.id_rs2_addr.value = 0x0C
    dut.id_uses_rs1.value = 1
    dut.id_uses_rs2.value = 1
    _drive_if_present(dut, "id_valid", 1)
    _drive_if_present(dut, "id_use_rs1", 1)
    _drive_if_present(dut, "id_use_rs2", 1)

    # Disable FP source usage and CSR serialization flags if present
    for fp_addr_port in ("id_fs1_addr", "id_fs2_addr", "id_fs3_addr",
                         "id_fp_rs1_addr", "id_fp_rs2_addr", "id_fp_rs3_addr"):
        _drive_if_present(dut, fp_addr_port, 0x00)
    for fp_use_port in ("id_uses_fs1", "id_uses_fs2", "id_uses_fs3",
                        "id_use_fs1", "id_use_fs2", "id_use_fs3",
                        "id_uses_fp_rs1", "id_uses_fp_rs2", "id_uses_fp_rs3"):
        _drive_if_present(dut, fp_use_port, 0)
    for csr_port in ("id_is_csr", "id_csr", "id_csr_op", "id_is_system",
                     "id_is_mret", "id_is_ecall", "id_is_ebreak",
                     "id_serialize", "id_csr_stall"):
        _drive_if_present(dut, csr_port, 0)

    # Valid integer instruction in ID/EX targeting rd=0x0C, initially not a load
    dut.id_ex_valid.value = 1
    _drive_if_present(dut, "id_ex_rd_addr", 0x0C)
    _drive_if_present(dut, "id_ex_rd", 0x0C)
    _drive_if_present(dut, "id_ex_reg_write", 1)
    _drive_if_present(dut, "id_ex_int_reg_write", 1)
    _drive_if_present(dut, "id_ex_rd_write", 1)
    _drive_if_present(dut, "id_ex_mem_read", 0)
    _drive_if_present(dut, "id_ex_is_load", 0)
    _drive_if_present(dut, "id_ex_load", 0)

    for fp_ex_port in ("id_ex_fp_mem_read", "id_ex_fp_load", "id_ex_is_fp_load",
                       "id_ex_flw", "id_ex_fp_reg_write", "id_ex_fd_write",
                       "id_ex_is_fp", "id_ex_fp_op", "id_ex_is_csr", "id_ex_csr"):
        _drive_if_present(dut, fp_ex_port, 0)
    _drive_if_present(dut, "id_ex_fd_addr", 0x00)
    _drive_if_present(dut, "id_ex_fp_rd_addr", 0x00)

    # Downstream stages and multicycle/redirect controls idle
    for inactive_port in ("ex_mem_valid", "ex_mem_is_csr", "ex_mem_is_fp",
                          "mem_wb_valid", "mem_wb_is_csr", "mem_wb_is_fp",
                          "div_busy", "ex_div_busy", "idiv_busy",
                          "fdiv_busy", "fsqrt_busy", "fpu_busy", "fp_busy",
                          "fdiv_sqrt_busy", "ex_busy", "multicycle_busy",
                          "ex_redirect", "id_redirect", "branch_taken",
                          "ex_branch_taken", "ex_jump", "jump_taken",
                          "trap_taken", "trap", "ex_trap", "mem_trap",
                          "wb_trap", "trap_flush", "mret_taken", "ex_mret",
                          "mem_mret", "wb_mret"):
        _drive_if_present(dut, inactive_port, 0)

    await Timer(1, unit="ns")

    baseline_observed = _read_control_outputs(dut)
    baseline_expected = (1, 1, 0, 1, 0, 0)
    assert baseline_observed == baseline_expected, (
        f"Normal-advance baseline mismatch for two-source STORE "
        f"(id_uses_rs1=1, id_uses_rs2=1) with id_ex_mem_read=0: "
        f"expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{baseline_expected}, got {baseline_observed}"
    )

    _drive_if_present(dut, "id_ex_mem_read", 1)
    _drive_if_present(dut, "id_ex_is_load", 1)
    _drive_if_present(dut, "id_ex_load", 1)
    await Timer(1, unit="ns")

    stall_observed = _read_control_outputs(dut)
    stall_expected = (0, 0, 0, 1, 1, 0)
    assert stall_observed == stall_expected, (
        f"Load-use rs2 stall mismatch for two-source STORE with id_rs1_addr=0x05, "
        f"id_rs2_addr=0x0C, id_ex_rd_addr=0x0C, id_ex_valid=1, id_ex_mem_read=1: "
        f"expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{stall_expected}, got {stall_observed}"
    )
