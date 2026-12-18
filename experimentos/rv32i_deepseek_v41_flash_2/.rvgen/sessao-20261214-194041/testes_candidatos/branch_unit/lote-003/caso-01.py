"""Cocotb test for the combinational `branch_unit` entity.

Focal behavior: with `is_branch = '1'` and `funct3 = "001"` (the inequality
selector, i.e. the BNE condition), an operand pair whose two 32-bit values are
equal must produce `taken = '0'`.

`branch_unit` is purely combinational: it has no clock port and no reset port,
so the test drives the four inputs, waits a short combinational delay, and
samples `taken`. No reset stimulus is applied and no internal signal is read.
"""

import cocotb
from cocotb.triggers import Timer


async def _drive_and_settle(dut, rs1_data, rs2_data, funct3, is_branch):
    """Drive all four combinational inputs and let `taken` settle."""
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    dut.is_branch.value = is_branch
    await Timer(1, unit="ns")


@cocotb.test()
async def test_inequality_not_taken_when_operands_equal(dut):
    """funct3="001" with equal operands must not take the branch."""
    # funct3 = "001" is the inequality selector (BNE).
    funct3_inequality = 0x1
    # A single equal operand pair. 0xFFFFFFFF is used so that a unit which
    # accidentally inspects one operand bit cannot pass by accident.
    equal_operand = 0xFFFFFFFF

    await _drive_and_settle(
        dut,
        rs1_data=equal_operand,
        rs2_data=equal_operand,
        funct3=funct3_inequality,
        is_branch=1,
    )

    observed = int(dut.taken.value)
    assert observed == 0, (
        "expected taken=0 for is_branch=1, funct3=0x1 (inequality), "
        f"rs1_data=0x{equal_operand:08X}, rs2_data=0x{equal_operand:08X}; "
        f"observed taken={observed}"
    )
