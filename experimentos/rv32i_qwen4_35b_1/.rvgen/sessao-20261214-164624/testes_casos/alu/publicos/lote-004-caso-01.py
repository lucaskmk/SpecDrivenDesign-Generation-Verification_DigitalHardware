"""Unit-level witness for the bitwise conjunction (AND) class of `alu`.

One focal causal behavior: for every position i, result(i) = a(i) and b(i).
Each result bit depends only on the corresponding a and b bits; there is no
carry or borrow propagation between positions, no flag, no truncation or
extension of either operand, and no dependence on signed/unsigned
interpretation.

The entity is purely combinational and stateless: it declares no clk, enable,
reset or handshake port, so this test simply drives all three declared inputs
to fully specified values, lets combinational settling elapse, and consumes the
single settled `result` word.  It is independently initialized by that first
drive (no prior state exists to establish) and is fully deterministic.

No RV32I instruction word is consumed at this boundary: `op` is the ALU's
private 4-bit selector taken straight from the Operations table (class "111" =
AND, a legal allocated behavior), so no instruction is hand-encoded or
assembled here and no branch/JAL label is involved.
"""

import cocotb
from cocotb.triggers import Timer

# Frozen operand pair for this class.  Every repeating 4-bit group of the pair
# contains all four input combinations, so conjunction is observable both where
# `a` already masks `b` (a='1', b='0'), where `b` contributes a '1' that
# conjunction must discard (a='0', b='1'), where both operands are '1' (the
# '1' is passed through) and where both are '0'.  The expected word is
# therefore neither all ones nor all zeros:
#   a = 0xCCCCCCCC -> repeating nibble 1100
#   b = 0x66666666 -> repeating nibble 0110
#   per-position pairs: (1,0), (1,1), (0,1), (0,0)
A_VALUE = 0xCCCCCCCC
B_VALUE = 0x66666666

# Operations table: op(2 downto 0) = "111" selects AND.  op(3) is a don't-care
# at this class; it is deliberately left at its don't-care value 0 and never
# varied here.
OP_AND = 0x7


def reference_and(a: int, b: int) -> int:
    """Independent reference model written from the per-bit conjunction rule.

    result(i) = a(i) and b(i), with no carry or borrow propagation between
    positions and no extension or truncation of either operand.  The loop only
    builds the expected word from the rule; the stimulus itself is a single
    frozen operand pair, not a sweep over bit positions.
    """
    expected = 0
    for i in range(32):
        if ((a >> i) & 1) == 1 and ((b >> i) & 1) == 1:
            expected |= 1 << i
    return expected


@cocotb.test()
async def test_alu_and(dut):
    # Drive every declared input port to a fully specified value.
    dut.a.value = A_VALUE
    dut.b.value = B_VALUE
    dut.op.value = OP_AND

    # Purely combinational: allow the settling time to elapse, then read.
    await Timer(1, unit="ns")

    expected = reference_and(A_VALUE, B_VALUE)
    observed = int(dut.result.value)

    # Single public observation: exact equality on all 32 bits of result.
    assert observed == expected, (
        f"AND class (op = 0x7) with a = 0x{A_VALUE:08X}, b = 0x{B_VALUE:08X}: "
        f"expected result 0x{expected:08X}, observed 0x{observed:08X}"
    )
