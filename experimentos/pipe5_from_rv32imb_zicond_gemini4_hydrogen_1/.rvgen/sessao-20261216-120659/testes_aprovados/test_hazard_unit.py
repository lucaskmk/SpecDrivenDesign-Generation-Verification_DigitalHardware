import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_hazard_unit_normal_advance(dut):
    """Smoke test: verify normal-advance outputs when no hazard, redirect, or div_busy is asserted."""
    dut.id_rs1_addr.value = 0x01
    dut.id_rs2_addr.value = 0x02
    dut.id_opcode.value = 0x13
    dut.id_ex_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x03
    dut.div_busy.value = 0
    dut.ex_redirect.value = 0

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
