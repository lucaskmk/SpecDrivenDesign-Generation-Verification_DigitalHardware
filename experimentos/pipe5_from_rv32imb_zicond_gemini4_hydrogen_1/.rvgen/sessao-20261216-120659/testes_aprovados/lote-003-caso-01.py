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
async def test_hazard_unit_load_use_rs1_stall(dut):
    """Verify load-use stall activation when ID/EX load rd matches IF/ID rs1."""
    # Support baseline: normal advance with OP-IMM (0x13), matching rs1/rd (0x05),
    # distinct non-zero rs2 (0x0C), and id_ex_mem_read = 0.
    dut.id_rs1_addr.value = 0x05
    dut.id_rs2_addr.value = 0x0C
    dut.id_opcode.value = 0x13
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
        "Load-use rs1 stall mismatch with id_ex_mem_read=1, id_opcode=0x13, "
        "id_rs1_addr=0x05, id_rs2_addr=0x0C, id_ex_rd_addr=0x05: "
        f"expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush)="
        f"{stall_expected}, got {stall_observed}"
    )
