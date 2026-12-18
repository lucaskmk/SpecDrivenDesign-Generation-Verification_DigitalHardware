"""Standalone Cocotb test for the combinational `alu` entity: the XOR class.

Focal causal behavior
---------------------
Under the XOR selector the contract states the per-bit rule

    result(i) = a(i) xor b(i)    for every position i from 0 to 31

Each result bit depends only on the corresponding `a` and `b` bits: no
position influences any other position, there is no carry or borrow between
positions, no flag is produced, and the operation is insensitive to the
signed/unsigned interpretation of either operand.  The observable is the
full 32-bit residue of that bitwise relation, with no truncation or
extension of either operand.

The entity declares only `a`, `b`, `op` and `result`.  It is purely
combinational and holds no state, so it declares no clock, no enable and no
reset port: the single stimulus below is applied in isolation, every declared
input port is driven to a fully specified value before anything is read, and
only the settled value of `result` is consumed.
"""

import cocotb
from cocotb.triggers import Timer


def xor_reference(a, b):
    """Reference model for the XOR row of the Operations table.

    This is a model helper, not a stimulus sweep: the expected word is built
    one position at a time directly from the per-bit rule
    ``result(i) = a(i) xor b(i)``, so the expectation is derived from the
    contract rather than from the device under test.
    """
    expected = 0
    for i in range(32):
        bit_a = (a >> i) & 0x1
        bit_b = (b >> i) & 0x1
        if bit_a != bit_b:
            expected |= 1 << i
    return expected


# XOR selector: op(2 downto 0) = "100".  op(3) is held fixed at '0' for this
# single case; no selector variant is introduced here.
OP_XOR = 0x4

# One frozen operand pair, held fixed for the entire test.
#   a = 0xF0F0F0F0  repeating nibble pattern F0.
#   b = 0x0F0F0FF0  overlaps a in the low half of the word (a & b = 0x000000F0,
#                   so bits 7..4 are '1' in both operands) and is disjoint from
#                   a in the high half of the word (a & b = 0x00000000 there),
#                   while bits 3..0 are '0' in both operands.
# The pair therefore exercises the per-bit relation both where the operands
# agree (both '0' and both '1') and where they disagree.
A_VALUE = 0xF0F0F0F0
B_VALUE = 0x0F0F0FF0

# Reference expectation for the frozen pair; the word-level relation
# 0xF0F0F0F0 ^ 0x0F0F0FF0 yields the same value, 0xFFFFFF00.
EXPECTED_RESULT = xor_reference(A_VALUE, B_VALUE)


@cocotb.test()
async def test_alu_xor(dut):
    """XOR realizes result(i) = a(i) xor b(i), witnessed once at the ports."""

    # Drive all three declared input ports to fully specified values before
    # anything is read.  The entity has no clk, no rst and no state, so there
    # is nothing to reset or initialize: this stimulus stands on its own.
    dut.a.value = A_VALUE
    dut.b.value = B_VALUE
    dut.op.value = OP_XOR

    # Purely combinational: let the result settle before reading it.
    await Timer(1, unit="ns")

    observed = int(dut.result.value)

    # Exact equality over all 32 bits of result, not a subset of the bits.
    assert observed == EXPECTED_RESULT, (
        f"XOR under op=0x{OP_XOR:X} with a=0x{A_VALUE:08X} and b=0x{B_VALUE:08X} "
        f"expected result 0x{EXPECTED_RESULT:08X}, observed 0x{observed:08X}"
    )
