import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_pc_unit_branch_taken_selects_pc_plus_imm(dut):
    """With only branch_taken asserted, the first edge after reset release commits pc + imm."""
    imm_value = 0x00000040          # non-zero, 4-aligned, not 4
    jalr_target_value = 0x00002000  # distinct even target
    expected_pc = (0x00000000 + imm_value) & 0xFFFFFFFF
    pc_plus4_value = 0x00000004

    # Drive every input to a known value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm.value = imm_value
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.jalr_target.value = jalr_target_value

    # Single clock for this DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Support: hold reset across one rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc_val = int(dut.pc.value)
    assert pc_val == 0x00000000, (
        f"Reset hold mismatch: expected pc=0x00000000, observed pc=0x{pc_val:08X}"
    )

    # Support: release reset in the middle of the clock cycle (falling edge), away from any rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    pc_val = int(dut.pc.value)
    assert pc_val == 0x00000000, (
        f"Post-release mismatch: expected pc=0x00000000, observed pc=0x{pc_val:08X}"
    )

    # New factor: assert only branch_taken before the first rising edge after release.
    dut.branch_taken.value = 1
    await Timer(1, unit="ns")
    pc_val = int(dut.pc.value)
    assert pc_val == 0x00000000, (
        f"Precondition mismatch before edge: expected pc=0x00000000, observed pc=0x{pc_val:08X}"
    )

    # Apply exactly one rising edge and sample after it settles.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc_val = int(dut.pc.value)

    assert pc_val == expected_pc, (
        f"Branch path mismatch: expected pc=0x{expected_pc:08X} (pc + imm), "
        f"observed pc=0x{pc_val:08X}"
    )
    assert pc_val != pc_plus4_value, (
        f"Branch path selected pc + 4: expected pc=0x{expected_pc:08X}, "
        f"observed pc=0x{pc_val:08X}"
    )
    assert pc_val != jalr_target_value, (
        f"Branch path selected jalr_target: expected pc=0x{expected_pc:08X}, "
        f"observed pc=0x{pc_val:08X}"
    )
