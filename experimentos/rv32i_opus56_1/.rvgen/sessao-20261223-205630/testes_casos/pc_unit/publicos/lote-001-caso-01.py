import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_target_follows_imm_without_clock_edge(dut):
    """pc_target = (pc + imm) mod 2^32 and follows imm with no clock edge."""
    # Hold reset asserted and clk stable low for the whole test, so pc is a
    # known zero and no clock edge can explain a change on pc_target.
    dut.clk.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.jalr_sum.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    expected_pc = 0x00000000
    assert dut.pc.value == expected_pc, (
        f"setup: rst=1, expected pc=0x{expected_pc:08X}, "
        f"observed pc={dut.pc.value}"
    )

    # Only imm changes from here on.
    cases = (
        ("zero offset", 0x00000000),
        ("positive aligned offset", 0x00000040),
        ("negative offset", 0xFFFFFFFC),
        ("offset with bit 0 set", 0x00000001),
    )

    for name, imm in cases:
        dut.imm.value = imm
        await Timer(1, unit="ns")

        # pc must stay zero, so imm alone accounts for the pc_target change.
        assert dut.pc.value == expected_pc, (
            f"{name}: imm=0x{imm:08X}, expected pc=0x{expected_pc:08X}, "
            f"observed pc={dut.pc.value}"
        )

        observed_pc = int(dut.pc.value)
        expected_target = (observed_pc + imm) & 0xFFFFFFFF
        assert dut.pc_target.value == expected_target, (
            f"{name}: pc=0x{observed_pc:08X}, imm=0x{imm:08X}, "
            f"expected pc_target=0x{expected_target:08X}, "
            f"observed pc_target={dut.pc_target.value}"
        )
