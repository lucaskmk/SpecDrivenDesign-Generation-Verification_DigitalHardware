import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_pc_unit_first_edge_after_release_jalr(dut):
    """With is_jalr=1 only, the first edge after a mid-cycle reset release loads jalr_target."""
    imm_value = 0x00000120          # not 0, not 4
    jalr_target_value = 0x00003A5C  # even, differs from 4, imm and imm+4
    expected_seq = 0x00000004       # pc + 4 from pc = 0x00000000
    expected_imm_path = imm_value   # pc + imm from pc = 0x00000000

    # Drive every input to a known value before starting the clock.
    dut.rst.value = 1
    dut.imm.value = imm_value
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.jalr_target.value = jalr_target_value

    # Single clock for this DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across a rising edge (support only).
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc_val = int(dut.pc.value)
    assert pc_val == 0x00000000, (
        f"Reset mismatch: expected pc=0x00000000, observed pc=0x{pc_val:08X}"
    )

    # Set up the focal factor: only is_jalr is 1, other controls stay 0.
    dut.is_jalr.value = 1
    dut.is_jal.value = 0
    dut.branch_taken.value = 0

    # Release reset in the middle of the clock cycle, away from any edge.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # Precondition: pc holds 0x00000000 after release and before the first edge.
    pc_val = int(dut.pc.value)
    assert pc_val == 0x00000000, (
        f"Post-release mismatch: expected pc=0x00000000 before first edge, "
        f"observed pc=0x{pc_val:08X}"
    )

    # Apply exactly one rising edge and sample after it settles.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc_val = int(dut.pc.value)
    assert pc_val == jalr_target_value, (
        f"JALR mismatch: expected pc=0x{jalr_target_value:08X}, "
        f"observed pc=0x{pc_val:08X}"
    )
    assert pc_val != expected_seq, (
        f"JALR path leaked pc+4: expected pc=0x{jalr_target_value:08X}, "
        f"observed pc=0x{pc_val:08X}"
    )
    assert pc_val != expected_imm_path, (
        f"JALR path leaked imm: expected pc=0x{jalr_target_value:08X}, "
        f"observed pc=0x{pc_val:08X}"
    )
