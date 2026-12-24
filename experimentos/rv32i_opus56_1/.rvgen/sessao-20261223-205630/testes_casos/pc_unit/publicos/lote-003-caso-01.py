import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_jal_selects_pc_target_on_rising_edge(dut):
    """With only is_jal active, a rising edge loads pc with pc_target."""
    mask = 0xFFFFFFFF
    start_pc = 0x0000000C
    imm = 0x00000044
    jalr_sum = 0x00000205

    sequential = (start_pc + 4) & mask
    target = (start_pc + imm) & mask
    jalr_next = jalr_sum & 0xFFFFFFFE

    # The current pc and all three next-PC sources must be distinguishable.
    assert len({start_pc, sequential, target, jalr_next}) == 4, (
        f"test data: expected four distinct values, observed "
        f"pc=0x{start_pc:08X}, pc_plus4=0x{sequential:08X}, "
        f"pc_target=0x{target:08X}, cleared jalr_sum=0x{jalr_next:08X}"
    )

    # Support: reset with clk low and every input driven to a known value.
    dut.clk.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.jalr_sum.value = 0x00000000
    dut.rst.value = 1
    await Timer(5, unit="ns")

    # Release reset while clk is stable low, away from any rising edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Support: sequential advance to the nonzero starting pc.
    for _ in range(start_pc // 4):
        dut.clk.value = 1
        await Timer(5, unit="ns")
        dut.clk.value = 0
        await Timer(5, unit="ns")

    assert dut.pc.value == start_pc, (
        f"support: expected starting pc=0x{start_pc:08X}, "
        f"observed pc={dut.pc.value}"
    )

    # Select JAL only, while clk is stable low.
    dut.imm.value = imm
    dut.jalr_sum.value = jalr_sum
    dut.is_jal.value = 1
    await Timer(5, unit="ns")

    # Observe the starting pc and the target immediately before the edge.
    assert dut.pc.value == start_pc, (
        f"before edge: expected pc=0x{start_pc:08X}, "
        f"observed pc={dut.pc.value}"
    )
    assert dut.pc_target.value == target, (
        f"before edge: pc=0x{start_pc:08X}, imm=0x{imm:08X}: "
        f"expected pc_target=0x{target:08X}, "
        f"observed pc_target={dut.pc_target.value}"
    )
    target_before_edge = int(dut.pc_target.value)

    # Selected rising edge; all other inputs remain stable.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert dut.pc.value == target_before_edge, (
        f"after JAL edge: starting pc=0x{start_pc:08X}, imm=0x{imm:08X}, "
        f"jalr_sum=0x{jalr_sum:08X}, is_jal=1, is_jalr=0, branch_taken=0: "
        f"expected pc=0x{target_before_edge:08X}, "
        f"observed pc={dut.pc.value}"
    )
