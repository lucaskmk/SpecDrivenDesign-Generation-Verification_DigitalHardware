import cocotb
from cocotb.triggers import Timer


# Combinational settling time used after every input change (no clock edge).
SETTLE_TIME_NS = 1

# funct3 selectors of the branch condition (RV32I encoding).
FUNCT3_BLTU = 0x6
FUNCT3_BGEU = 0x7


async def settle(dut):
    """Let the purely combinational outputs settle after an input change."""
    await Timer(SETTLE_TIME_NS, unit="ns")


def sample_taken(dut):
    """Read taken as a 0/1 integer; a metavalue raises an exception."""
    return int(dut.taken.value)


@cocotb.test()
async def test_branch_unit_bltu_unsigned_sign_boundary(dut):
    """Signedness isolation on pair P5 (R_split) for the unsigned ordering.

    rs1 = 0x80000000 (bit 31 set, 2^31 unsigned) and rs2 = 0x00000001.
    Unsigned: rs1 > rs2, so BLTU (funct3 = 0x6) must give taken = '0'.
    Consistency complement on the same pair: BGEU (funct3 = 0x7) must give '1'.
    Only funct3 changes between the two observations; operands are held fixed.
    """
    rs1_value = 0x80000000
    rs2_value = 0x00000001

    # Drive every input to a defined value before the first settling step.
    dut.rs1_data.value = rs1_value
    dut.rs2_data.value = rs2_value
    dut.funct3.value = FUNCT3_BLTU

    await settle(dut)

    # Focal behavior: unsigned less-than on the sign-boundary pair.
    observed = sample_taken(dut)
    expected = 0
    assert observed == expected, (
        f"BLTU (funct3=0x6) with rs1=0x80000000, rs2=0x00000001 "
        f"(unsigned rs1 > rs2): expected taken={expected:#x}, "
        f"observed taken={observed:#x}"
    )

    # Necessary complement on the same operand pair: unsigned greater-or-equal.
    dut.funct3.value = FUNCT3_BGEU

    await settle(dut)

    observed_bgeu = sample_taken(dut)
    expected_bgeu = 1
    assert observed_bgeu == expected_bgeu, (
        f"BGEU (funct3=0x7) with rs1=0x80000000, rs2=0x00000001 "
        f"(unsigned rs1 >= rs2): expected taken={expected_bgeu:#x}, "
        f"observed taken={observed_bgeu:#x}"
    )
