import cocotb
from cocotb.triggers import Timer


def bitwise_golden(op_a, op_b, sel):
    """Independent golden model for the three bitwise selector codes of `alu`.

    sel 0x7 -> bitwise exclusive OR
    sel 0x8 -> bitwise inclusive OR
    sel 0x9 -> bitwise AND
    """
    if sel == 0x7:
        return op_a ^ op_b
    if sel == 0x8:
        return op_a | op_b
    if sel == 0x9:
        return op_a & op_b
    raise ValueError("selector 0x{:X} is not a bitwise code".format(sel))


async def drive_and_observe(dut, op_a, op_b, sel, name):
    """Drive the full input triple, let the combinational logic settle, and
    return the observed `result` after checking it against the golden model.

    All three input ports are driven to defined values on every call, so the
    observation is always taken from a fully defined input state.
    """
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    dut.alu_sel.value = sel
    await Timer(1, unit="ns")

    expected = bitwise_golden(op_a, op_b, sel)
    observed = int(dut.result.value)
    assert observed == expected, (
        "{} mismatch for op_a=0x{:08X}, op_b=0x{:08X}, alu_sel=0x{:X}: "
        "expected 0x{:08X}, observed 0x{:08X}".format(
            name, op_a, op_b, sel, expected, observed
        )
    )
    return observed


@cocotb.test()
async def test_alu_bitwise_decode(dut):
    """T8 - bitwise operation decode: XOR (0x7), OR (0x8), AND (0x9).

    Focal causal behavior: each bitwise selector code applies a distinct
    bitwise function of both operands to the `result` port.  The discriminating
    operand pair is complementary across the full word width, which makes the
    three expected results pairwise distinct.  The all-zero/all-one pair is
    only a confirmation, because XOR and OR coincide there.

    The comparison flags cmp_lt_s and cmp_lt_u belong to a different semantic
    factor and are deliberately not observed in this case.
    """
    # ------------------------------------------------------------------
    # Discriminating vector: complementary bit pattern over the full word.
    # op_a = 0xF0F0F0F0, op_b = 0x0FF00FF0
    #   XOR -> 0xFF00FF00, OR -> 0xFFF0FFF0, AND -> 0x00F000F0
    # All three expected values differ, so any permutation of the three
    # codes fails.
    # ------------------------------------------------------------------
    op_a = 0xF0F0F0F0
    op_b = 0x0FF00FF0

    xor_result = await drive_and_observe(dut, op_a, op_b, 0x7, "XOR")
    or_result = await drive_and_observe(dut, op_a, op_b, 0x8, "OR")
    and_result = await drive_and_observe(dut, op_a, op_b, 0x9, "AND")

    # The three functions must be pairwise distinguishable on this vector.
    assert xor_result != or_result, (
        "XOR and OR are not distinguishable on the complementary operand "
        "pair: both produced 0x{:08X}".format(xor_result)
    )
    assert xor_result != and_result, (
        "XOR and AND are not distinguishable on the complementary operand "
        "pair: both produced 0x{:08X}".format(xor_result)
    )
    assert or_result != and_result, (
        "OR and AND are not distinguishable on the complementary operand "
        "pair: both produced 0x{:08X}".format(or_result)
    )

    # ------------------------------------------------------------------
    # Confirmation vector: all-zero / all-one operand pair.
    # op_a = 0x00000000, op_b = 0xFFFFFFFF
    #   XOR -> 0xFFFFFFFF, OR -> 0xFFFFFFFF, AND -> 0x00000000
    # XOR and OR coincide here, so this vector confirms the decode but does
    # not replace the discriminating witness above.
    # ------------------------------------------------------------------
    op_a = 0x00000000
    op_b = 0xFFFFFFFF

    await drive_and_observe(dut, op_a, op_b, 0x7, "XOR")
    await drive_and_observe(dut, op_a, op_b, 0x8, "OR")
    await drive_and_observe(dut, op_a, op_b, 0x9, "AND")

    # Leave the component with a fully defined input state.
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000000
    dut.alu_sel.value = 0x7
    await Timer(1, unit="ns")
