import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_fp_forward_to_fs1_only(dut):
    """A valid non-load EX/MEM FP producer matching ex_rs1 selects 0x1 on fwd_fs1 only."""
    # Forward select codes from the component contract
    sel_id_ex = 0x0
    sel_ex_mem = 0x1

    # Distinct, nonzero EX source indices; the producer matches only the first
    ex_rs1 = 0x05
    ex_rs2 = 0x0A
    ex_rs3 = 0x13

    # ID stage inputs: inactive
    dut.id_valid.value = 0
    dut.id_serialize.value = 0
    dut.id_rs1.value = 0x06
    dut.id_rs2.value = 0x09
    dut.id_rs3.value = 0x14
    dut.id_use_rs1.value = 0
    dut.id_use_rs2.value = 0
    dut.id_use_fs1.value = 0
    dut.id_use_fs2.value = 0
    dut.id_use_fs3.value = 0

    # ID/EX stage inputs: only the source indices matter for forwarding
    dut.ex_valid.value = 0
    dut.ex_serialize.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_int_we.value = 0
    dut.ex_fp_we.value = 0
    dut.ex_rd.value = 0x00
    dut.ex_rs1.value = ex_rs1
    dut.ex_rs2.value = ex_rs2
    dut.ex_rs3.value = ex_rs3
    dut.ex_wait.value = 0
    dut.ex_redirect.value = 0

    # EX/MEM stage inputs: valid non-load producer writing f5
    dut.mem_valid.value = 1
    dut.mem_serialize.value = 0
    dut.mem_mem_read.value = 0
    dut.mem_int_we.value = 0
    dut.mem_fp_we.value = 1
    dut.mem_rd.value = ex_rs1
    dut.mem_redirect.value = 0

    # MEM/WB stage inputs: invalid
    dut.wb_valid.value = 0
    dut.wb_int_we.value = 0
    dut.wb_fp_we.value = 0
    dut.wb_rd.value = 0x00

    await Timer(1, unit="ns")

    # Focal behavior: the FP select for the first source takes the EX/MEM result
    observed = int(dut.fwd_fs1.value)
    assert observed == sel_ex_mem, (
        f"fwd_fs1: expected 0x{sel_ex_mem:X} (EX/MEM result), "
        f"observed 0x{observed:X}"
    )

    # Same source index, but the integer register file is separate
    observed = int(dut.fwd_rs1.value)
    assert observed == sel_id_ex, (
        f"fwd_rs1: expected 0x{sel_id_ex:X} (ID/EX operand, an FP write must "
        f"not match an integer source), observed 0x{observed:X}"
    )

    # Selects whose source index does not match the producer
    for name, signal in (
        ("fwd_rs2", dut.fwd_rs2),
        ("fwd_fs2", dut.fwd_fs2),
        ("fwd_fs3", dut.fwd_fs3),
    ):
        observed = int(signal.value)
        assert observed == sel_id_ex, (
            f"{name}: expected 0x{sel_id_ex:X} (ID/EX operand), "
            f"observed 0x{observed:X}"
        )

    # Forwarding alone must not request any stall or flush
    for name, signal in (
        ("stall_pc", dut.stall_pc),
        ("stall_if_id", dut.stall_if_id),
        ("stall_id_ex", dut.stall_id_ex),
        ("flush_if_id", dut.flush_if_id),
        ("flush_id_ex", dut.flush_id_ex),
        ("flush_ex_mem", dut.flush_ex_mem),
    ):
        observed = int(signal.value)
        assert observed == 0, f"{name}: expected 0 (inactive), observed {observed}"
