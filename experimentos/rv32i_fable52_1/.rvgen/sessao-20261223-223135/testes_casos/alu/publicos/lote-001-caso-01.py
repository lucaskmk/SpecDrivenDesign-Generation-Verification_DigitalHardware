import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

# Fixed operand pair from strategy T1 (first pair, same as the smoke test).
OPERAND_A = 0xF0F0A5C3
OPERAND_B = 0x0000FF07

OP_NAMES = {
    0x0: "ADD",
    0x1: "SUB",
    0x2: "SLL",
    0x3: "SLT",
    0x4: "SLTU",
    0x5: "XOR",
    0x6: "SRL",
    0x7: "SRA",
    0x8: "OR",
    0x9: "AND",
    0xA: "PASS_B",
    0xB: "UNASSIGNED",
    0xC: "UNASSIGNED",
    0xD: "UNASSIGNED",
    0xE: "UNASSIGNED",
    0xF: "UNASSIGNED",
}

# Assigned codes whose results are not one-bit comparison outcomes.
NON_COMPARISON_OPS = (0x0, 0x1, 0x2, 0x5, 0x6, 0x7, 0x8, 0x9, 0xA)
UNASSIGNED_OPS = (0xB, 0xC, 0xD, 0xE, 0xF)

# Values stated in the contract for the first T1 pair.
CONTRACT_EXPECTED = {
    0x0: 0xF0F1A4CA,
    0x1: 0xF0EFA6BC,
    0x2: 0x7852E180,
    0x3: 0x00000001,
    0x4: 0x00000000,
    0x5: 0xF0F05AC4,
    0x6: 0x01E1E14B,
    0x7: 0xFFE1E14B,
    0x8: 0xF0F0FFC7,
    0x9: 0x0000A503,
    0xA: 0x0000FF07,
    0xB: 0x00000000,
    0xC: 0x00000000,
    0xD: 0x00000000,
    0xE: 0x00000000,
    0xF: 0x00000000,
}


def to_signed32(value):
    """Two's-complement signed interpretation of a 32-bit value."""
    value &= MASK32
    return value - 0x100000000 if value & 0x80000000 else value


def alu_reference(a, b, alu_op):
    """Reference model taken from the ALU contract operation table."""
    a &= MASK32
    b &= MASK32
    shamt = b & 0x1F
    if alu_op == 0x0:
        return (a + b) & MASK32
    if alu_op == 0x1:
        return (a - b) & MASK32
    if alu_op == 0x2:
        return (a << shamt) & MASK32
    if alu_op == 0x3:
        return 1 if to_signed32(a) < to_signed32(b) else 0
    if alu_op == 0x4:
        return 1 if a < b else 0
    if alu_op == 0x5:
        return a ^ b
    if alu_op == 0x6:
        return a >> shamt
    if alu_op == 0x7:
        return (to_signed32(a) >> shamt) & MASK32
    if alu_op == 0x8:
        return a | b
    if alu_op == 0x9:
        return a & b
    if alu_op == 0xA:
        return b
    return 0x00000000


@cocotb.test()
async def test_alu_op_selector_sweep_fixed_pair(dut):
    """T1: with a and b held fixed, alu_op alone selects the function on result."""
    a = OPERAND_A
    b = OPERAND_B

    expected_by_op = {op: alu_reference(a, b, op) for op in range(16)}

    # ------------------------------------------------------------------
    # Reference-model-only pre-assertions (the device is not touched yet).
    # ------------------------------------------------------------------
    assert a != 0 and b != 0, (
        f"fixed operands must both be non-zero: a=0x{a:08X} b=0x{b:08X}"
    )

    for op in range(16):
        assert expected_by_op[op] == CONTRACT_EXPECTED[op], (
            f"reference model disagrees with contract table for "
            f"a=0x{a:08X} b=0x{b:08X} alu_op=0x{op:X} ({OP_NAMES[op]}): "
            f"contract 0x{CONTRACT_EXPECTED[op]:08X}, "
            f"model 0x{expected_by_op[op]:08X}"
        )

    # Nine non-comparison codes: non-zero and pairwise distinct.
    # SLT and SLTU are deliberately excluded from this pre-assertion.
    for op in NON_COMPARISON_OPS:
        assert expected_by_op[op] != 0, (
            f"reference value must be non-zero for a=0x{a:08X} b=0x{b:08X} "
            f"alu_op=0x{op:X} ({OP_NAMES[op]}): expected non-zero, "
            f"observed 0x{expected_by_op[op]:08X}"
        )
    for i, op_x in enumerate(NON_COMPARISON_OPS):
        for op_y in NON_COMPARISON_OPS[i + 1:]:
            assert expected_by_op[op_x] != expected_by_op[op_y], (
                f"reference values must be distinct for a=0x{a:08X} "
                f"b=0x{b:08X}: alu_op=0x{op_x:X} ({OP_NAMES[op_x]}) gives "
                f"0x{expected_by_op[op_x]:08X} and alu_op=0x{op_y:X} "
                f"({OP_NAMES[op_y]}) gives 0x{expected_by_op[op_y]:08X}"
            )

    # Comparison codes: reference values are exactly one or zero.
    for op in (0x3, 0x4):
        assert expected_by_op[op] in (0x00000000, 0x00000001), (
            f"comparison reference must be 0x00000000 or 0x00000001 for "
            f"a=0x{a:08X} b=0x{b:08X} alu_op=0x{op:X} ({OP_NAMES[op]}): "
            f"observed 0x{expected_by_op[op]:08X}"
        )

    # ------------------------------------------------------------------
    # Device sweep: a and b stay fixed, only alu_op changes.
    # ------------------------------------------------------------------
    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = 0x0
    await Timer(1, unit="ns")

    for op in range(16):
        dut.alu_op.value = op
        await Timer(1, unit="ns")

        raw = dut.result.value
        try:
            observed = int(raw)
        except ValueError:
            assert False, (
                f"{OP_NAMES[op]} a=0x{a:08X} b=0x{b:08X} alu_op=0x{op:X}: "
                f"expected 0x{expected_by_op[op]:08X}, observed unresolved "
                f"value {raw}"
            )

        expected = expected_by_op[op]
        assert observed == expected, (
            f"{OP_NAMES[op]} a=0x{a:08X} b=0x{b:08X} alu_op=0x{op:X}: "
            f"expected 0x{expected:08X}, observed 0x{observed:08X}"
        )

        if op in UNASSIGNED_OPS:
            assert observed == 0x00000000, (
                f"unassigned code must give zero with non-zero operands: "
                f"a=0x{a:08X} b=0x{b:08X} alu_op=0x{op:X}: "
                f"expected 0x00000000, observed 0x{observed:08X}"
            )
