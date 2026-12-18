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
async def test_hazard_unit_ex_redirect_flush(dut):
    """Verify EX control redirect flush when ex_redirect is asserted without div_busy or load-use hazard."""
    dut.id_rs1_addr.value = 0x05
    dut.id_rs2_addr.value = 0x0C
    dut.id_opcode.value = 0x13
    dut.id_ex_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x17
    dut.div_busy.value = 0
    dut.ex_redirect.value = 0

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
