import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_jalr_successor_row(dut):
    """JALR successor row (priority 2), entered from the reset-released state.

    With jal deasserted and jalr asserted, exactly one registered update
    loads pc with ((rs1_data + imm_i) mod 2**32) & 0xFFFFFFFE. The result
    must be independent of the pre-edge pc. Note: pc_logic exposes decoded
    immediates and single-bit selectors through its public ports (there is
    no instruction-word port), so no RV32I instruction assembly is required
    for this stimulus; every selector below is driven, never observed.
    """

    # ---- Support path (already witnessed elsewhere; not new coverage) ----
    # Drive every input to a defined level and hold clk stable at '0', so
    # no rising edge coincides with reset assertion or deassertion.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.jal.value = 0
    dut.jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm_j.value = 0x00000000
    dut.imm_i.value = 0x00000000
    dut.imm_b.value = 0x00000000
    dut.rs1_data.value = 0x00000000

    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during asynchronous reset, "
        f"observed {int(dut.pc.value):#010x}"
    )

    # Release reset with clk still stable; pc holds 0x00000000 (no edge yet).
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 after reset release with no rising edge, "
        f"observed {int(dut.pc.value):#010x}"
    )

    # ---- New factor: assert the jalr selector (priority row 2) ----
    # Mutually distinguishable operands whose sum is even, so the mandated
    # bit-0 clear is transparent and introduces no second behavioral factor.
    rs1_value = 0x00002000
    imm_i_value = 0x00000008
    imm_j_value = 0x00000020  # feeds the non-selected JAL candidate
    imm_b_value = 0x00000040  # feeds the non-selected branch candidate
    pre_edge_pc = 0x00000000

    dut.jal.value = 0
    dut.jalr.value = 1
    dut.branch_taken.value = 0
    dut.rs1_data.value = rs1_value
    dut.imm_i.value = imm_i_value
    dut.imm_j.value = imm_j_value
    dut.imm_b.value = imm_b_value

    await Timer(1, unit="ns")  # stimulus stable before the rising edge

    # Normative JALR transformation: sum reduced modulo 2**32, then only
    # bit 0 of the sum cleared.
    expected = ((rs1_value + imm_i_value) & 0xFFFFFFFF) & 0xFFFFFFFE

    # Successor candidates from the rows that must NOT win in this vector.
    default_candidate = (pre_edge_pc + 4) & 0xFFFFFFFF
    jal_candidate = (pre_edge_pc + imm_j_value) & 0xFFFFFFFF
    branch_candidate = (pre_edge_pc + imm_b_value) & 0xFFFFFFFF

    # ---- Exactly one registered update cycle ----
    dut.clk.value = 1  # rising edge with the stimulus above stable
    await Timer(1, unit="ns")

    observed = int(dut.pc.value)
    cocotb.log.info(
        f"vector (rst=0, jal=0, jalr=1, branch_taken=0, "
        f"imm_j={imm_j_value:#010x}, imm_i={imm_i_value:#010x}, "
        f"imm_b={imm_b_value:#010x}, rs1_data={rs1_value:#010x}, "
        f"edge_index=1) -> pc={observed:#010x}"
    )

    assert observed == expected, (
        f"expected JALR successor pc={expected:#010x}, "
        f"observed {observed:#010x}"
    )
    assert observed != default_candidate, (
        f"observed pc={observed:#010x} equals the default-row candidate "
        f"{default_candidate:#010x}; the jalr row must produce the masked sum"
    )
    assert observed != jal_candidate, (
        f"observed pc={observed:#010x} equals the JAL candidate "
        f"{jal_candidate:#010x}; jal is deasserted, so the jalr row must win"
    )
    assert observed != branch_candidate, (
        f"observed pc={observed:#010x} equals the branch candidate "
        f"{branch_candidate:#010x}; branch_taken is deasserted, so the "
        f"jalr row must win"
    )
