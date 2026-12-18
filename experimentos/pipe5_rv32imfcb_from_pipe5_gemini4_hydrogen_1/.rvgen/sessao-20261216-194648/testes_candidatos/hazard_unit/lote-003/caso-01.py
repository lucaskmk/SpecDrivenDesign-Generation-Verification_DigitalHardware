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


def _assert_flush_enable_invariant(observed, context):
    _, if_id_en, if_id_flush, id_ex_en, id_ex_flush, _ = observed
    assert if_id_flush <= if_id_en, (
        f"IF/ID flush/enable invariant violated ({context}): "
        f"if_id_flush={if_id_flush} while if_id_en={if_id_en}"
    )
    assert id_ex_flush <= id_ex_en, (
        f"ID/EX flush/enable invariant violated ({context}): "
        f"id_ex_flush={id_ex_flush} while id_ex_en={id_ex_en}"
    )


@cocotb.test()
async def test_hazard_unit_csr_mret_serialization_stall(dut):
    """Verify CSR/MRET serialization stall assertion and normal-advance recovery upon pipeline drain."""
    normal_advance = (1, 1, 0, 1, 0, 0)
    id_stall = (0, 0, 0, 1, 1, 0)

    # Drive all non-focal inputs to known inactive baseline values.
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
    dut.id_ex_mem_read.value = 0
    dut.id_ex_fp_mem_read.value = 0
    dut.id_ex_rd_addr.value = 0x00
    dut.div_busy.value = 0
    dut.fpu_busy.value = 0
    dut.ex_redirect.value = 0
    dut.ex_trap.value = 0

    # Baseline: non-CSR/non-MRET instruction advances normally regardless of upstream stage validity.
    dut.id_is_csr_or_mret.value = 0
    for id_ex_valid, ex_mem_valid in ((0, 0), (1, 0), (0, 1), (1, 1)):
        dut.id_ex_valid.value = id_ex_valid
        dut.ex_mem_valid.value = ex_mem_valid
        await Timer(1, unit="ns")

        observed = _read_control_outputs(dut)
        ctx = f"id_is_csr_or_mret=0, id_ex_valid={id_ex_valid}, ex_mem_valid={ex_mem_valid}"
        _assert_flush_enable_invariant(observed, ctx)
        assert observed == normal_advance, (
            f"Expected normal-advance {normal_advance} for {ctx}, got {observed}"
        )

    # CSR/MRET in IF/ID stalls while older valid instructions drain through ID/EX and EX/MEM,
    # then transitions back to normal advance once both upstream stages are empty.
    dut.id_is_csr_or_mret.value = 1
    csr_sequence = (
        (1, 1, id_stall),
        (1, 0, id_stall),
        (0, 1, id_stall),
        (0, 0, normal_advance),
    )
    for id_ex_valid, ex_mem_valid, expected in csr_sequence:
        dut.id_ex_valid.value = id_ex_valid
        dut.ex_mem_valid.value = ex_mem_valid
        await Timer(1, unit="ns")

        observed = _read_control_outputs(dut)
        ctx = f"id_is_csr_or_mret=1, id_ex_valid={id_ex_valid}, ex_mem_valid={ex_mem_valid}"
        _assert_flush_enable_invariant(observed, ctx)
        assert observed == expected, (
            f"Expected {expected} for {ctx}, got {observed}"
        )
