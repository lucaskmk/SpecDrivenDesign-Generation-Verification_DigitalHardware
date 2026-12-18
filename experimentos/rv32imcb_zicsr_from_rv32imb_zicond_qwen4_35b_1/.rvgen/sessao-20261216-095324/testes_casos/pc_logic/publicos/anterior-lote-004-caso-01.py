import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_jalr_selector_route(dut):
    """Focal behavior: pc_src = "11" routes next_pc to the JALR target.

    Distinguishing set S (all four candidate targets pairwise distinct):
      pc       = 0x00001000
      imm_i    = 0x00000030
      imm_b    = 0x00000020
      imm_j    = 0x00000010
      rs1_data = 0x00002000

    Candidates:
      sequential = pc + 4              = 0x00001004
      branch     = pc + imm_b          = 0x00001020
      jal        = pc + imm_j          = 0x00001010
      jalr       = rs1_data + imm_i    = 0x00002030 (even sum, bit-0 mask is a no-op)

    Only pc_src is varied to the JALR code; every operand is held constant.
    trap/mret are held inactive so the priority (trap > MRET > JAL > JALR >
    branch > pc_seq) resolves deterministically to the pc_src-selected route.
    """
    # Drive every public input to a known value from the distinguishing set.
    dut.pc.value = 0x00001000
    dut.is_compr.value = 0            # uncompressed -> pc_seq = pc + 4
    dut.imm_i.value = 0x00000030
    dut.imm_b.value = 0x00000020
    dut.imm_j.value = 0x00000010
    dut.rs1_data.value = 0x00002000
    dut.trap.value = 0                # no synchronous trap
    dut.trap_vec.value = 0x00000000
    dut.mret.value = 0                # no MRET
    dut.mepc.value = 0x00000000
    dut.pc_src.value = 0b11           # JALR selector code (current contract)

    # Allow the combinational logic to settle (no clock in this entity).
    await Timer(1, unit="ns")

    pc_seq = int(dut.pc_seq.value)
    next_pc = int(dut.next_pc.value)

    # Always-on sequential successor: pc + 4, independent of pc_src.
    assert pc_seq == 0x00001004, (
        f"expected pc_seq = 0x00001004, observed 0x{pc_seq:08X}"
    )

    # JALR route: next_pc equals (rs1_data + imm_i) mod 2^32 with bit 0 cleared.
    # The chosen operands sum to 0x00002030 (even), so the mandatory bit-0
    # mask is a no-op and the observed value is the raw sum.
    assert next_pc == 0x00002030, (
        f"expected next_pc = 0x00002030 (JALR target), observed 0x{next_pc:08X}"
    )

    # The JALR target must be distinct from all three other candidate targets,
    # proving the selector actually routed to the JALR path and not another.
    assert next_pc != 0x00001004, (
        "next_pc must differ from the sequential successor 0x00001004"
    )
    assert next_pc != 0x00001020, (
        "next_pc must differ from the taken-branch target 0x00001020"
    )
    assert next_pc != 0x00001010, (
        "next_pc must differ from the JAL target 0x00001010"
    )
