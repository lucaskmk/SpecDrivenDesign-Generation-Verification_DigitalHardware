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


def _assert_outputs(dut, expected, context):
    observed = _read_outputs(dut)
    assert observed == expected, (
        f"{context}: expected (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush) "
        f"= {expected}, got {observed}"
    )
    _, if_id_en, if_id_flush, id_ex_en, id_ex_flush, _ = observed
    assert if_id_flush <= if_id_en, (
        f"{context}: flush-enable invariant violated on IF/ID "
        f"(if_id_flush={if_id_flush}, if_id_en={if_id_en})"
    )
    assert id_ex_flush <= id_ex_en, (
        f"{context}: flush-enable invariant violated on ID/EX "
        f"(id_ex_flush={id_ex_flush}, id_ex_en={id_ex_en})"
    )


def _drive_baseline(dut):
    dut.id_rs1_addr.value = 0x00
    dut.id_rs2_addr.value = 0x00
    dut.id_uses_rs1.value = 0
    dut.id_uses_rs2.value = 0
    dut.id_fs1_addr.value = 0x05
    dut.id_fs2_addr.value = 0x0C
    dut.id_fs3_addr.value = 0x17
    dut.id_uses_fs1.value = 0
    dut.id_uses_fs2.value = 0
    dut.id_uses_fs3.value = 0
    dut.id_is_csr_or_mret.value = 0
    dut.id_ex_valid.value = 1
    dut.id_ex_mem_read.value = 0
    dut.id_ex_fp_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x05
    dut.ex_mem_valid.value = 0
    dut.div_busy.value = 0
    dut.fpu_busy.value = 0
    dut.ex_redirect.value = 0
    dut.ex_trap.value = 0


@cocotb.test()
async def test_hazard_unit_fp_load_use_stall(dut):
    """Verify FP load-use hazard detection asserts ID-stage stall when id_ex_fp_mem_read is enabled."""
    normal_advance = (1, 1, 0, 1, 0, 0)
    id_stage_stall = (0, 0, 0, 1, 1, 0)

    cases = [
        ("fs1", 0x05, 1, 0, 0),
        ("fs2", 0x0C, 0, 1, 0),
        ("fs3", 0x17, 0, 0, 1),
    ]

    for src_name, rd_addr, uses_fs1, uses_fs2, uses_fs3 in cases:
        _drive_baseline(dut)
        dut.id_ex_rd_addr.value = rd_addr
        dut.id_uses_fs1.value = uses_fs1
        dut.id_uses_fs2.value = uses_fs2
        dut.id_uses_fs3.value = uses_fs3
        dut.id_ex_fp_mem_read.value = 0

        await Timer(1, unit="ns")
        _assert_outputs(
            dut,
            normal_advance,
            f"FP source {src_name} matching rd=0x{rd_addr:02X} with id_ex_fp_mem_read=0",
        )

        dut.id_ex_fp_mem_read.value = 1
        await Timer(1, unit="ns")
        _assert_outputs(
            dut,
            id_stage_stall,
            f"FP source {src_name} matching rd=0x{rd_addr:02X} with id_ex_fp_mem_read=1",
        )
