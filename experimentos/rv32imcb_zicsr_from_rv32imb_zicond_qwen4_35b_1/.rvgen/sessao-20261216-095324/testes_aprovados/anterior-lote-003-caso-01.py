import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_logic_jal_selector_route(dut):
    """JAL (highest-priority) selector route: next_pc must equal pc + imm_j."""
    # Distinguishing input set S: the four candidate targets are pairwise distinct.
    pc = 0x00001000
    imm_i = 0x00000030
    imm_b = 0x00000020
    imm_j = 0x00000010
    rs1_data = 0x00002000

    # Candidate targets under S (all modulo 2^32).
    seq_target = (pc + 4) & 0xFFFFFFFF              # 0x00001004
    jal_target = (pc + imm_j) & 0xFFFFFFFF          # 0x00001010
    branch_target = (pc + imm_b) & 0xFFFFFFFF       # 0x00001020
    jalr_target = (rs1_data + imm_i) & 0xFFFFFFFE   # 0x00002030 (sum already even)

    # Drive every input to a known value; only pc_src selects the JAL route.
    dut.pc.value = pc
    dut.imm_i.value = imm_i
    dut.imm_b.value = imm_b
    dut.imm_j.value = imm_j
    dut.rs1_data.value = rs1_data
    dut.pc_src.value = 0b10  # JAL, highest-priority selector code ("10" = JAL)
    dut.is_compr.value = 0   # 32-bit instruction: pc_seq = pc + 4
    dut.trap.value = 0       # no synchronous trap
    dut.mret.value = 0       # no MRET
    dut.trap_vec.value = 0x00000000
    dut.mepc.value = 0x00000000

    # Allow the combinational logic to settle.
    await Timer(1, unit="ns")

    next_pc = int(dut.next_pc.value)
    pc_seq = int(dut.pc_seq.value)

    # JAL route: next_pc must equal pc + imm_j.
    assert next_pc == jal_target, (
        f"expected next_pc = 0x{jal_target:08X} (pc + imm_j), "
        f"observed 0x{next_pc:08X}"
    )

    # The routed JAL target must differ from the other three candidates.
    assert next_pc != seq_target, (
        f"JAL target 0x{next_pc:08X} must differ from sequential "
        f"successor 0x{seq_target:08X}"
    )
    assert next_pc != branch_target, (
        f"JAL target 0x{next_pc:08X} must differ from taken-branch "
        f"target 0x{branch_target:08X}"
    )
    assert next_pc != jalr_target, (
        f"JAL target 0x{next_pc:08X} must differ from JALR target "
        f"0x{jalr_target:08X}"
    )

    # Always-on second observable: pc_seq = pc + 4, independent of pc_src.
    assert pc_seq == seq_target, (
        f"expected pc_seq = 0x{seq_target:08X}, "
        f"observed 0x{pc_seq:08X}"
    )
