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


def _set_if_present(dut, port_name, value):
    if hasattr(dut, port_name):
        getattr(dut, port_name).value = value


def _drive_optional_inputs(dut):
    for port_name in (
        "id_uses_rs2",
        "id_uses_rs3",
        "id_uses_fs1",
        "id_uses_fs2",
        "id_uses_fs3",
        "id_uses_fp_rs1",
        "id_uses_fp_rs2",
        "id_uses_fp_rs3",
        "id_rs1_is_fp",
        "id_rs2_is_fp",
        "id_rs3_is_fp",
        "id_ex_rd_is_fp",
        "id_ex_fp_mem_read",
        "id_ex_fp_reg_write",
        "id_ex_reg_write",
        "id_is_csr",
        "id_csr_en",
        "id_is_system",
        "id_is_mret",
        "id_mret",
        "id_is_fp",
        "id_ex_is_csr",
        "ex_mem_is_csr",
        "ex_mem_valid",
        "mem_wb_valid",
        "ex_mem_mem_read",
        "id_trap",
        "mem_trap",
        "wb_trap",
        "ex_mret",
        "mem_mret",
        "mem_redirect",
        "fdiv_busy",
        "fsqrt_busy",
        "mul_busy",
        "fp_busy",
    ):
        _set_if_present(dut, port_name, 0)

    for addr_port in (
        "id_rs3_addr",
        "id_fs1_addr",
        "id_fs2_addr",
        "id_fs3_addr",
        "id_fp_rs1_addr",
        "id_fp_rs2_addr",
        "id_fp_rs3_addr",
        "id_ex_fp_rd_addr",
        "ex_mem_rd_addr",
    ):
        _set_if_present(dut, addr_port, 0x00)

    for valid_port in ("id_valid", "if_id_valid"):
        _set_if_present(dut, valid_port, 1)


@cocotb.test()
async def test_hazard_unit_ex_redirect_flush(dut):
    """Verify EX control redirect flush when ex_redirect is asserted without div_busy or load-use hazard."""
    _drive_optional_inputs(dut)

    dut.id_rs1_addr.value = 0x05
    dut.id_rs2_addr.value = 0x0C
    dut.id_uses_rs1.value = 1
    dut.id_ex_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x17
    dut.id_ex_valid.value = 1
    dut.div_busy.value = 0
    dut.fpu_busy.value = 0
    dut.ex_redirect.value = 0
    dut.ex_trap.value = 0

    await Timer(1, unit="ns")

    baseline_observed = _read_control_outputs(dut)
    baseline_expected = (1, 1, 0, 1, 0, 0)
    assert baseline_observed == baseline_expected, (
        f"Normal-advance baseline mismatch: expected "
        f"(pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)={baseline_expected}, "
        f"got {baseline_observed}"
    )

    dut.ex_redirect.value = 1
    await Timer(1, unit="ns")

    redirect_observed = _read_control_outputs(dut)
    redirect_expected = (1, 1, 1, 1, 1, 0)
    assert redirect_observed == redirect_expected, (
        f"EX redirect flush mismatch: expected "
        f"(pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)={redirect_expected}, "
        f"got {redirect_observed}"
    )
