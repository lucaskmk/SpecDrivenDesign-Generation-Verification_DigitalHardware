import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mret_passthrough_selects_mepc_unmodified(dut):
    """Class H: MRET level-sensitive override selects mepc as next-PC target
    when trap is inactive, passed through unmodified (no bit masking)."""

    # -----------------------------------------------------------------------
    # Support witness: sequential route (pc_src="00", trap='0', mret='0').
    # Establishes that the sequential route works so that MRET overriding it
    # is meaningful.  Not counted as new coverage.
    # -----------------------------------------------------------------------
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000030
    dut.imm_b.value = 0x00000020
    dut.imm_j.value = 0x00000010
    dut.rs1_data.value = 0x00002000
    dut.pc_src.value = 0x0   # "00" = sequential / not taken
    dut.is_compr.value = 0   # 32-bit instruction -> pc + 4
    dut.trap.value = 0
    dut.trap_vec.value = 0x00003000
    dut.mepc.value = 0x00004000
    dut.mret.value = 0

    await Timer(1, unit="ns")

    seq_target = 0x00001004  # pc + 4
    assert int(dut.pc_seq.value) == seq_target, (
        "support: expected pc_seq=0x%08X, observed 0x%08X"
        % (seq_target, int(dut.pc_seq.value))
    )
    assert int(dut.next_pc.value) == seq_target, (
        "support: expected next_pc=0x%08X (sequential), observed 0x%08X"
        % (seq_target, int(dut.next_pc.value))
    )

    # -----------------------------------------------------------------------
    # Main test: MRET override with pc_src="00" (sequential code).
    # MRET must override the sequential route; next_pc = mepc verbatim.
    # -----------------------------------------------------------------------
    dut.mret.value = 1

    await Timer(1, unit="ns")

    mepc_val = 0x00004000
    assert int(dut.next_pc.value) == mepc_val, (
        "MRET override (pc_src=00): expected next_pc=0x%08X (mepc), "
        "observed 0x%08X" % (mepc_val, int(dut.next_pc.value))
    )
    # pc_seq must remain the sequential successor, unaffected by MRET
    assert int(dut.pc_seq.value) == seq_target, (
        "MRET override (pc_src=00): pc_seq must remain 0x%08X, "
        "observed 0x%08X" % (seq_target, int(dut.pc_seq.value))
    )

    # -----------------------------------------------------------------------
    # MRET beats JALR (pc_src="11") with hostile operands on the JALR path.
    # -----------------------------------------------------------------------
    dut.pc_src.value = 0x3  # "11" = JALR
    # Hostile operands that would produce JALR target 0x00002030 if selected
    dut.rs1_data.value = 0x00002000
    dut.imm_i.value = 0x00000030

    await Timer(1, unit="ns")

    assert int(dut.next_pc.value) == mepc_val, (
        "MRET vs JALR: expected next_pc=0x%08X (mepc), observed 0x%08X"
        % (mepc_val, int(dut.next_pc.value))
    )
    assert int(dut.pc_seq.value) == seq_target, (
        "MRET vs JALR: pc_seq must remain 0x%08X, observed 0x%08X"
        % (seq_target, int(dut.pc_seq.value))
    )

    # -----------------------------------------------------------------------
    # Bit 1 preservation: mepc = 0x00002002 -> next_pc = 0x00002002.
    # A mask of 0xFFFFFFFC would give 0x00002000 and must fail.
    # -----------------------------------------------------------------------
    dut.mepc.value = 0x00002002

    await Timer(1, unit="ns")

    bit1_val = 0x00002002
    assert int(dut.next_pc.value) == bit1_val, (
        "MRET bit-1 preservation: expected next_pc=0x%08X, observed 0x%08X"
        % (bit1_val, int(dut.next_pc.value))
    )

    # -----------------------------------------------------------------------
    # Zero mepc: mepc = 0x00000000 -> next_pc = 0x00000000.
    # -----------------------------------------------------------------------
    dut.mepc.value = 0x00000000

    await Timer(1, unit="ns")

    assert int(dut.next_pc.value) == 0x00000000, (
        "MRET zero mepc: expected next_pc=0x00000000, observed 0x%08X"
        % int(dut.next_pc.value)
    )

    # -----------------------------------------------------------------------
    # Odd mepc: mepc = 0x00002001 -> next_pc = 0x00002001.
    # No masking at all on this path; bit 0 is preserved.
    # -----------------------------------------------------------------------
    dut.mepc.value = 0x00002001

    await Timer(1, unit="ns")

    odd_val = 0x00002001
    assert int(dut.next_pc.value) == odd_val, (
        "MRET no-mask (odd mepc): expected next_pc=0x%08X, observed 0x%08X"
        % (odd_val, int(dut.next_pc.value))
    )

    # -----------------------------------------------------------------------
    # Compressed instruction (is_compr='1'): pc_seq changes to pc+2 but
    # MRET still selects mepc verbatim.  Confirms pc_seq is unaffected by
    # the MRET override for both instruction widths.
    # -----------------------------------------------------------------------
    dut.is_compr.value = 1  # 16-bit instruction
    dut.mepc.value = 0x00004000

    await Timer(1, unit="ns")

    seq_compr = 0x00001002  # pc + 2
    assert int(dut.pc_seq.value) == seq_compr, (
        "MRET compressed: expected pc_seq=0x%08X, observed 0x%08X"
        % (seq_compr, int(dut.pc_seq.value))
    )
    assert int(dut.next_pc.value) == mepc_val, (
        "MRET compressed: expected next_pc=0x%08X (mepc), observed 0x%08X"
        % (mepc_val, int(dut.next_pc.value))
    )
