import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_taken_branch_successor(dut):
    """
    Focal behavior: taken-branch successor selection (priority row 3).

    With rst deasserted and exactly one successor update applied while
    branch_taken is asserted and both jal and jalr are deasserted, the
    registered pc loads (pre-edge pc + imm_b) mod 2^32, with no masking,
    alignment or canonicalisation on this path, and holds the result on
    the public pc output until the next update.
    """
    # Drive every input port to a known, defined level.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_j.value = 0x00000000
    dut.imm_i.value = 0x00000000
    dut.imm_b.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.branch_taken.value = 0
    dut.jal.value = 0
    dut.jalr.value = 0

    # --- Support (not focal coverage): reset asserted, clk stable, no edge ---
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during reset, "
        f"observed {int(dut.pc.value):#010x}"
    )

    # --- Support: reset deasserted, clk still stable, no edge ---
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc retained at 0x00000000 after reset release, "
        f"observed {int(dut.pc.value):#010x}"
    )

    # --- Focal stimulus: taken-branch row (priority row 3) ---
    # branch_taken asserted; jal and jalr deasserted.
    # imm_b is chosen to be pairwise distinguishable from:
    #   - the fixed sequential step (pc + 4)
    #   - the jal candidate (pc + imm_j)
    #   - the jalr candidate ((rs1_data + imm_i) & 0xFFFFFFFE)
    dut.branch_taken.value = 1
    dut.jal.value = 0
    dut.jalr.value = 0
    dut.imm_b.value = 0x00000040     # branch offset: 64
    dut.imm_j.value = 0x00000020     # non-participating jal offset: 32
    dut.imm_i.value = 0x00000008     # non-participating jalr offset: 8
    dut.rs1_data.value = 0x00002000  # non-participating jalr base

    # Pre-edge pc is 0x00000000 (established by reset release, no edge yet).
    pre_edge_pc = 0x00000000
    expected_branch = (pre_edge_pc + 0x00000040) & 0xFFFFFFFF   # 0x00000040
    sequential_candidate = (pre_edge_pc + 4) & 0xFFFFFFFF       # 0x00000004
    jal_candidate = (pre_edge_pc + 0x00000020) & 0xFFFFFFFF     # 0x00000020
    jalr_candidate = ((0x00002000 + 0x00000008) & 0xFFFFFFFF) & 0xFFFFFFFE
    # 0x00002008

    # Verify all four candidates are pairwise distinct so that any wrong
    # selection or operand leak is observable.
    candidates = [expected_branch, sequential_candidate,
                  jal_candidate, jalr_candidate]
    assert len(set(candidates)) == 4, (
        f"candidates not pairwise distinct: "
        f"branch=0x{expected_branch:08x}, seq=0x{sequential_candidate:08x}, "
        f"jal=0x{jal_candidate:08x}, jalr=0x{jalr_candidate:08x}"
    )

    # Allow stimulus to settle before the rising edge.
    await Timer(1, unit="ns")

    # Apply exactly one rising edge (the single successor update).
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Observe the registered pc after the rising edge.
    observed = int(dut.pc.value)

    # Focal assertion: pc equals (pre-edge pc + imm_b) mod 2^32 exactly.
    assert observed == expected_branch, (
        f"expected pc=0x{expected_branch:08x} after taken-branch update, "
        f"observed 0x{observed:08x}"
    )

    # Discriminating assertions: observed pc must differ from every
    # non-selected row's candidate, proving the branch row won and no
    # lower-priority operand leaked into the result.
    assert observed != sequential_candidate, (
        f"observed pc=0x{observed:08x} coincides with sequential-step "
        f"candidate 0x{sequential_candidate:08x}"
    )
    assert observed != jal_candidate, (
        f"observed pc=0x{observed:08x} coincides with jal candidate "
        f"0x{jal_candidate:08x}"
    )
    assert observed != jalr_candidate, (
        f"observed pc=0x{observed:08x} coincides with jalr candidate "
        f"0x{jalr_candidate:08x}"
    )
