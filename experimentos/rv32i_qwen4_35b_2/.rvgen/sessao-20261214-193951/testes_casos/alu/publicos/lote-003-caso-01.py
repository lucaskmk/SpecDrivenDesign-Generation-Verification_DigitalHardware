import cocotb
from cocotb.triggers import Timer

# Support condition only: the selector is held at the already-witnessed ADD
# code. This case does not sweep alu_sel and does not observe result; it
# varies only the operand sign region to witness the comparison-flag path.
ALU_SEL_ADD = 0x0


def signed32(value):
    """Two's-complement interpretation of a 32-bit value."""
    value &= 0xFFFFFFFF
    if value & 0x80000000:
        return value - 0x100000000
    return value


def unsigned32(value):
    """Unsigned interpretation of a 32-bit value."""
    return value & 0xFFFFFFFF


async def drive_and_settle(dut, op_a, op_b, alu_sel):
    """Drive every declared input port with defined logic values, then allow
    one combinational settling interval before sampling outputs."""
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    dut.alu_sel.value = alu_sel
    await Timer(1, unit="ns")


@cocotb.test()
async def test_alu_cmp_lt_signed_unsigned_disagreement(dut):
    # Focal behavior: cmp_lt_s and cmp_lt_u are independent pure functions of
    # (op_a, op_b). The directed pair straddles the 32-bit signed/unsigned
    # boundary so the two orderings disagree; the mirrored pair exchanges only
    # operand order. The component is stateless, so driving all inputs to
    # defined values is the complete initialization; no clock or reset exists.
    #
    # Pair 1: op_a = 0x7FFFFFFF, op_b = 0x80000000
    #   signed:   2147483647 < -2147483648 -> False -> cmp_lt_s = 0
    #   unsigned: 2147483647 <  2147483648 -> True  -> cmp_lt_u = 1
    # Pair 2 (mirror): op_a = 0x80000000, op_b = 0x7FFFFFFF
    #   signed:   -2147483648 < 2147483647 -> True  -> cmp_lt_s = 1
    #   unsigned: 2147483648 < 2147483647  -> False -> cmp_lt_u = 0
    pairs = (
        (0x7FFFFFFF, 0x80000000),
        (0x80000000, 0x7FFFFFFF),
    )

    for op_a, op_b in pairs:
        await drive_and_settle(dut, op_a, op_b, ALU_SEL_ADD)

        observed_lt_s = int(dut.cmp_lt_s.value)
        observed_lt_u = int(dut.cmp_lt_u.value)

        # Golden model: each flag is computed independently from its own
        # interpretation of the operands; neither flag is derived from the
        # other and no single comparison result is reused for both.
        golden_lt_s = 1 if signed32(op_a) < signed32(op_b) else 0
        golden_lt_u = 1 if unsigned32(op_a) < unsigned32(op_b) else 0

        assert observed_lt_s == golden_lt_s, (
            f"cmp_lt_s mismatch for op_a=0x{op_a:08X}, op_b=0x{op_b:08X}: "
            f"expected {golden_lt_s}, observed {observed_lt_s}"
        )
        assert observed_lt_u == golden_lt_u, (
            f"cmp_lt_u mismatch for op_a=0x{op_a:08X}, op_b=0x{op_b:08X}: "
            f"expected {golden_lt_u}, observed {observed_lt_u}"
        )
