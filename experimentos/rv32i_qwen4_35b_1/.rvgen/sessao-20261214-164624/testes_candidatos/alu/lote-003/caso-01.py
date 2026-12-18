"""Standalone Cocotb test for the combinational `alu` entity.

Focal causal behavior
---------------------
The bitwise disjunction OR: result(i) = a(i) or b(i) for every position i
from 0 to 31. Each result bit depends only on the corresponding a and b
bits; there is no carry or borrow propagation between positions, no flag of
any kind is produced, neither operand is truncated, extended or masked, and
the operation is insensitive to the signed/unsigned interpretation of either
operand.

Interface and timing
--------------------
`alu` declares exactly four ports: a, b, op (inputs) and result (output).
It is purely combinational -- it declares no clock, no enable, no reset and
no handshake -- so this test drives the three inputs to fully specified
values, waits for the combinational settling time, and compares all 32 bits
of `result` against an independent reference model written directly from the
per-bit disjunction rule. No internal node, datapath signal or selector
decode expression is inspected, and no clock/reset signal is driven.

Selector
--------
The selector is held at the OR class for the whole stimulus:
op(2 downto 0) = "110". op(3) carries no meaning at this class, so it is
held at '0' and is deliberately not varied in this case.
"""

import cocotb
from cocotb.triggers import Timer

# OR class selector: op(2 downto 0) = 0x6 ("110"), op(3) = 0.
OP_OR = 0x6

# Frozen operand pair for this single stimulus.
# Every 4-bit group of `a` is 0xA and every 4-bit group of `b` is 0xC, so the
# pair contains, in every group, all four input combinations:
#   a(i) = 1, b(i) = 0 -> result bit 1  (a already covers b)
#   a(i) = 0, b(i) = 1 -> result bit 1  (b contributes a new 1)
#   a(i) = 1, b(i) = 1 -> result bit 1  (both operands agree on 1)
#   a(i) = 0, b(i) = 0 -> result bit 0  (both operands agree on 0)
# The disjunction is therefore observable both where `a` already covers `b`
# and where `b` contributes new 1 bits, and the result is not trivially all
# ones nor all zeros.
A_VALUE = 0xA5A5A5A5
B_VALUE = 0x3C3C3C3C


def or_reference(a: int, b: int) -> int:
    """Reference model for OR, built only from the per-bit disjunction rule.

    result(i) = a(i) or b(i) for i in 0..31. The model never consults the
    device under test: it walks the 32 positions independently, so no carry
    or borrow can move between positions and no operand is truncated,
    extended or masked.
    """
    expected = 0
    for i in range(32):
        bit_a = (a >> i) & 1
        bit_b = (b >> i) & 1
        if bit_a == 1 or bit_b == 1:
            expected |= 1 << i
    return expected & 0xFFFFFFFF


@cocotb.test()
async def test_alu_or_bitwise_disjunction(dut):
    # Independently initialize every declared input port to a fully
    # specified value before the first read of the output.
    dut.a.value = A_VALUE
    dut.b.value = B_VALUE
    dut.op.value = OP_OR

    # Purely combinational: let the settled value of result appear before
    # consuming it. No clock edge, reset or handshake is involved.
    await Timer(1, unit="ns")

    # Expected word from the independent per-bit reference model.
    expected = or_reference(A_VALUE, B_VALUE)

    # Self-check of the reference model itself (touches only the model, not
    # the DUT): the per-bit walk must agree with the disjunction rule
    # applied to the very operands stated in this stimulus.
    assert expected == (A_VALUE | B_VALUE) & 0xFFFFFFFF, (
        f"reference model disagrees with the disjunction rule: expected "
        f"0x{(A_VALUE | B_VALUE) & 0xFFFFFFFF:08X}, model produced "
        f"0x{expected:08X}"
    )

    # Single public observation: exact equality of all 32 bits of result.
    observed = int(dut.result.value)
    assert observed == expected, (
        f"OR of a=0x{A_VALUE:08X} and b=0x{B_VALUE:08X} under the OR "
        f"selector op=0x{OP_OR:01X} should give result "
        f"0x{expected:08X}, observed 0x{observed:08X}"
    )
