import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_taken_branch_target_routing(dut):
    # Distinguishing input set S: all four candidate targets pairwise distinct.
    # pc+4 = 0x00001004, JAL = 0x00001010, branch = 0x00001020, JALR = 0x00002030.
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000030
    dut.imm_b.value = 0x00000020
    dut.imm_j.value = 0x00000010
    dut.rs1_data.value = 0x00002000

    # Hold the distinguishing set constant; change only the selector to the
    # taken-branch code.
    dut.pc_src.value = 0b01

    # Purely combinational outputs settle within the same evaluation.
    await Timer(1, unit="ns")

    # Focal causal behavior: next_pc must equal the branch target pc + imm_b.
    expected_branch_target = 0x00001020
    observed = int(dut.next_pc.value)
    assert observed == expected_branch_target, (
        f"expected next_pc = 0x{expected_branch_target:08X} (taken branch target), "
        f"observed 0x{observed:08X}"
    )

    # The taken-branch target must be distinct from every other candidate
    # target of the distinguishing set, so a mis-decode is detectable.
    seq_successor = 0x00001004
    jal_target = 0x00001010
    jalr_target = 0x00002030
    assert observed != seq_successor, (
        f"taken branch target must differ from sequential successor "
        f"0x{seq_successor:08X}, observed 0x{observed:08X}"
    )
    assert observed != jal_target, (
        f"taken branch target must differ from JAL target "
        f"0x{jal_target:08X}, observed 0x{observed:08X}"
    )
    assert observed != jalr_target, (
        f"taken branch target must differ from JALR target "
        f"0x{jalr_target:08X}, observed 0x{observed:08X}"
    )

    # Support observable carried over from existing witnesses: pc_plus4 is
    # always-on and must remain pc + 4 = 0x00001004 under the taken-branch
    # selector code.
    assert int(dut.pc_plus4.value) == seq_successor, (
        f"expected pc_plus4 = 0x{seq_successor:08X}, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )
