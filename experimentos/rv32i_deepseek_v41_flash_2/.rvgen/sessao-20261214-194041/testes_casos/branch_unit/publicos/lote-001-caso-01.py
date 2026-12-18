"""Cocotb test for `branch_unit`: `is_branch='0'` masking dominance.

Focal behavior: when `is_branch='0'`, `taken` must be `'0'` even though
`funct3` selects a valid condition and the operands satisfy it.

The operand pair and `funct3` are reused unchanged from the equality-taken
witness (`rs1_data = rs2_data = 0x00000000`, `funct3 = "000"`); only
`is_branch` is varied. `branch_unit` is purely combinational, so no clock and
no reset stimulus are used.
"""

import cocotb
from cocotb.triggers import Timer

# Baseline witness vector: the equality condition is satisfied by these
# operands, so with is_branch='1' the unit must report taken='1'.
RS1_EQUAL = 0x00000000
RS2_EQUAL = 0x00000000
FUNCT3_EQ = 0x0  # "000": equality


async def _apply(dut, rs1_data, rs2_data, funct3, is_branch):
    """Drive the four combinational inputs and let `taken` settle."""
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    dut.is_branch.value = is_branch
    await Timer(1, unit="ns")


@cocotb.test()
async def test_is_branch_low_masks_taken(dut):
    """is_branch='0' forces taken='0' for the equality-satisfying operand pair."""
    # Support witness: the same operands and funct3 with is_branch='1' satisfy
    # the equality condition, so taken must be '1'.
    await _apply(dut, RS1_EQUAL, RS2_EQUAL, FUNCT3_EQ, 1)
    observed = int(dut.taken.value)
    assert observed == 1, (
        "baseline witness: expected taken=1 for rs1_data=0x00000000, "
        f"rs2_data=0x00000000, funct3=0x0, is_branch=1, got {observed}"
    )

    # Focal case: change only is_branch to '0'; the mask must dominate the
    # satisfied equality condition.
    await _apply(dut, RS1_EQUAL, RS2_EQUAL, FUNCT3_EQ, 0)
    observed = int(dut.taken.value)
    assert observed == 0, (
        "expected taken=0 when is_branch=0 masks a satisfied equality "
        "condition (rs1_data=0x00000000, rs2_data=0x00000000, funct3=0x0), "
        f"got {observed}"
    )

    # Confirm the mask is the cause rather than a stale value: restoring
    # is_branch='1' with the same operands and funct3 brings taken back to '1'.
    await _apply(dut, RS1_EQUAL, RS2_EQUAL, FUNCT3_EQ, 1)
    observed = int(dut.taken.value)
    assert observed == 1, (
        "expected taken=1 after restoring is_branch=1 with unchanged operands "
        f"and funct3, got {observed}"
    )
