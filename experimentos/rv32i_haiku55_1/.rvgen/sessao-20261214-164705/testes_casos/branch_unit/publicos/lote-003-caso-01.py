import cocotb
from cocotb.triggers import Timer


# Identical-operand, non-sign-boundary pattern reused from the BEQ equal-operand
# witness (lote-002-caso-01). Pair P2 in the plan.
IDENTICAL_OPERAND = 0x00000001

# funct3 selectors from the branch_unit Operations table.
# funct3(0) = 0 selects the first mnemonic of the equality pair (BEQ),
# funct3(0) = 1 selects the negated member (BNE). Only the selector changes
# between the support and focal observations.
FUNCT3_BEQ = 0x0  # 0b000 -> BEQ
FUNCT3_BNE = 0x1  # 0b001 -> BNE


@cocotb.test()
async def test_branch_unit_bne_identical_operands_not_taken(dut):
    """BNE on identical operands must not be taken (taken = '0').

    Support: BEQ with rs1 == rs2 (identical-operand pattern 0x00000001)
             observes taken = '1'. This only confirms the operand pair is
             equal under the same settling; it is not counted as new coverage.
    Focal:   keep the operand pair unchanged, change only funct3 to the negated
             member of the equality pair (BNE), and observe taken = '0'.
    """
    # Drive every input to a defined value before the first read.
    dut.rs1_data.value = IDENTICAL_OPERAND
    dut.rs2_data.value = IDENTICAL_OPERAND
    dut.funct3.value = FUNCT3_BEQ

    # Single combinational settling step; no clock is used.
    await Timer(1, unit="ns")

    # Support observation: BEQ on identical operands must be taken.
    support_taken = int(dut.taken.value)
    assert support_taken == 1, (
        f"Support BEQ with rs1=rs2=0x{IDENTICAL_OPERAND:08X}: "
        f"expected taken=0x1, observed taken=0x{support_taken:X}"
    )

    # Focal stimulus: change only the selector. Operands are not touched.
    dut.funct3.value = FUNCT3_BNE

    # Single settling step for the focal observation.
    await Timer(1, unit="ns")

    # Confirm the operands were not changed by the focal step.
    assert int(dut.rs1_data.value) == IDENTICAL_OPERAND, (
        f"rs1_data changed during focal step: expected 0x{IDENTICAL_OPERAND:08X}, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == IDENTICAL_OPERAND, (
        f"rs2_data changed during focal step: expected 0x{IDENTICAL_OPERAND:08X}, "
        f"observed 0x{int(dut.rs2_data.value):08X}"
    )

    # Focal observation: BNE on identical operands must not be taken.
    focal_taken = int(dut.taken.value)
    assert focal_taken == 0, (
        f"BNE with rs1=rs2=0x{IDENTICAL_OPERAND:08X}: "
        f"expected taken=0x0, observed taken=0x{focal_taken:X}"
    )
