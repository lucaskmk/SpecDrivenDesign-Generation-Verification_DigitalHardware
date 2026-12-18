import cocotb
from cocotb.triggers import Timer


def _set_if_present(dut, port_name, value):
    if hasattr(dut, port_name):
        getattr(dut, port_name).value = value


@cocotb.test()
async def test_hazard_unit_normal_advance(dut):
    """Smoke test: verify normal-advance outputs when no hazard, redirect, or div_busy is asserted."""
    dut.id_rs1_addr.value = 0x01
    dut.id_rs2_addr.value = 0x02
    dut.id_ex_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x03
    dut.div_busy.value = 0
    dut.ex_redirect.value = 0

    optional_inputs = {
        "id_uses_rs1": 1,
        "id_uses_rs2": 0,
        "id_uses_fs1": 0,
        "id_uses_fs2": 0,
        "id_uses_fs3": 0,
        "id_fs1_addr": 0x04,
        "id_fs2_addr": 0x05,
        "id_fs3_addr": 0x06,
        "id_rs3_addr": 0x06,
        "id_valid": 1,
        "id_is_csr": 0,
        "id_csr": 0,
        "id_csr_op": 0,
        "id_csr_stall": 0,
        "id_is_sys": 0,
        "id_sys": 0,
        "id_serialize": 0,
        "id_ex_valid": 0,
        "id_ex_fp_mem_read": 0,
        "id_ex_mem_read_fp": 0,
        "id_ex_fp_load": 0,
        "id_ex_flw": 0,
        "id_ex_fd_addr": 0x07,
        "id_ex_fp_rd_addr": 0x07,
        "id_ex_rd_fp_addr": 0x07,
        "id_ex_is_csr": 0,
        "id_ex_fp_reg_write": 0,
        "id_ex_reg_write_fp": 0,
        "ex_mem_valid": 0,
        "ex_mem_is_csr": 0,
        "ex_mem_redirect": 0,
        "mem_wb_valid": 0,
        "mem_wb_redirect": 0,
        "fpu_busy": 0,
        "fp_busy": 0,
        "fdiv_busy": 0,
        "fsqrt_busy": 0,
        "fdiv_sqrt_busy": 0,
        "fp_div_busy": 0,
        "ex_busy": 0,
        "trap_redirect": 0,
        "mem_redirect": 0,
        "wb_redirect": 0,
        "trap_taken": 0,
        "ex_trap": 0,
        "mem_trap": 0,
        "wb_trap": 0,
        "mret_taken": 0,
        "ex_mret": 0,
        "mem_mret": 0,
        "wb_mret": 0,
    }
    for name, val in optional_inputs.items():
        _set_if_present(dut, name, val)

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
    assert observed == expected, (
        f"Normal advance mismatch: expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{expected}, got {observed}"
    )
