import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_pc_unit_jal_first_edge_after_release(dut):
    """With only is_jal asserted, the first edge after a mid-cycle reset
    release commits pc + imm (pc = 0x00000000, so the result is imm)."""
    imm_value = 0x00000120           # non-zero, 4-aligned, positive, not 4
    jalr_value = 0x00008000          # even, differs from imm, 4 and imm + 4
    pc_plus4_value = 0x00000004      # pc + 4 for pc = 0x00000000

    # Drive every input to a known value before starting the clock.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm.value = imm_value
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.jalr_target.value = jalr_value

    # Single clock for this DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: hold reset across a rising edge.
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Release reset mid-cycle, away from any rising edge.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal stimulus: only is_jal asserted (applied mid-cycle, before the next edge).
    dut.imm.value = imm_value
    dut.jalr_target.value = jalr_value
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.is_jal.value = 1
    await Timer(1, unit="ns")

    # Support precondition: pc is still zero before the first edge.
    pc_before = int(dut.pc.value)
    assert pc_before == 0x00000000, (
        f"PC before first edge mismatch: expected pc=0x00000000, "
        f"observed pc=0x{pc_before:08X}"
    )

    # Exactly one rising edge, then let it settle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc_after = int(dut.pc.value)
    expected_pc = (0x00000000 + imm_value) & 0xFFFFFFFF

    assert pc_after == expected_pc, (
        f"JAL first edge mismatch: expected pc=0x{expected_pc:08X} (pc + imm), "
        f"observed pc=0x{pc_after:08X}"
    )
    assert pc_after != pc_plus4_value, (
        f"JAL selected the sequential source: expected pc=0x{expected_pc:08X}, "
        f"observed pc=0x{pc_after:08X} equal to pc + 4=0x{pc_plus4_value:08X}"
    )
    assert pc_after != jalr_value, (
        f"JAL selected the JALR source: expected pc=0x{expected_pc:08X}, "
        f"observed pc=0x{pc_after:08X} equal to jalr_target=0x{jalr_value:08X}"
    )
