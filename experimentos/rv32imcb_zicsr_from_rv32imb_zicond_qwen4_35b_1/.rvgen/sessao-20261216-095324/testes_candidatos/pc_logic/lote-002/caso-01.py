import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_jalr_odd_sum_bit0_cleared_bit1_preserved(dut):
    """Class C focal case: on the JALR route (pc_src="11", trap='0', mret='0'),
    an odd operand sum rs1_data + imm_i has its bit 0 forced to 0 while bits
    [31:1] pass through unchanged; in particular bit 1 is preserved."""

    # pc_logic has no clk and no rst port: drive every declared input to a
    # known value and let the combinational outputs settle.
    pc = 0x00001000
    rs1_data = 0x00002001
    imm_i = 0x00000002  # raw sum 0x00002003: odd, bit 1 = 1

    dut.pc.value = pc
    dut.imm_i.value = imm_i
    dut.imm_b.value = 0x00000020  # would give 0x00001020 on the branch route
    dut.imm_j.value = 0x00000010  # would give 0x00001010 on the JAL route
    dut.rs1_data.value = rs1_data
    dut.pc_src.value = 0x3        # "11" = JALR route
    dut.is_compr.value = 0        # 32-bit instruction -> pc_seq = pc + 4
    dut.trap.value = 0            # no higher-priority trap override
    dut.trap_vec.value = 0xFFFFFFFF
    dut.mepc.value = 0x00004000
    dut.mret.value = 0            # no higher-priority MRET override

    await Timer(1, unit="ns")

    raw_sum = (rs1_data + imm_i) & 0xFFFFFFFF
    expected = raw_sum & 0xFFFFFFFE  # bit 0 cleared, bits [31:1] unchanged

    got_next = int(dut.next_pc.value)
    got_seq = int(dut.pc_seq.value)

    # Stimulus precondition: the sum must be odd, otherwise the mandatory
    # bit-0 mask would be a no-op and the transformation would not be
    # witnessed.
    assert raw_sum % 2 == 1, (
        "stimulus precondition violated: expected an odd operand sum, "
        "observed rs1_data+imm_i = 0x%08X" % raw_sum
    )

    # Focal observation: next_pc is the sum with bit 0 forced to zero.
    assert got_next == expected, (
        "JALR route with odd sum: expected next_pc = 0x%08X "
        "(sum 0x%08X with bit 0 cleared), observed next_pc = 0x%08X"
        % (expected, raw_sum, got_next)
    )

    # The mask changes exactly one bit of the odd sum: bit 0 only.
    assert (got_next ^ raw_sum) == 0x1, (
        "bit-0 mask must differ from the raw odd sum in bit 0 only: "
        "expected next_pc XOR sum = 0x00000001, observed 0x%08X"
        % (got_next ^ raw_sum)
    )

    # Bits [31:1] pass through unchanged; the driven sum has bit 1 = 1, so
    # bit 1 must survive on next_pc (a 0xFFFFFFFC mask would clear it).
    assert (got_next >> 1) == (raw_sum >> 1), (
        "bits [31:1] of the JALR sum must pass through unchanged: "
        "expected sum >> 1 = 0x%08X, observed next_pc >> 1 = 0x%08X"
        % (raw_sum >> 1, got_next >> 1)
    )
    assert ((got_next >> 1) & 0x1) == 1, (
        "bit 1 of the JALR target must be preserved: expected bit 1 = 1, "
        "observed next_pc = 0x%08X" % got_next
    )

    # Second observable: pc_seq is always-on and unaffected by the JALR
    # route; for is_compr = '0' it is pc + 4 (modulo 2^32).
    assert got_seq == (pc + 4) & 0xFFFFFFFF, (
        "pc_seq always-on: expected 0x%08X (pc = 0x%08X + 4), "
        "observed pc_seq = 0x%08X" % ((pc + 4) & 0xFFFFFFFF, pc, got_seq)
    )
