"""Unit test for the combinational `alu` entity: SUB selection at op = "1000".

Focal causal behavior
---------------------
SUB computes (a - b) modulo 2**32 and is selected when op(2 downto 0) = "000"
(the ADD/SUB class) together with op(3) = '1', i.e. op = 0x8.  This is the
first meaningful discriminator of op(3): the same low three bits select ADD
when op(3) = '0' and SUB when op(3) = '1'.  An existing ADD witness cannot
cover SUB, because the two operations share the whole class "000" and differ
only in that single bit, so SUB receives its own public-port observation here.

Interface notes
---------------
The `alu` entity declares exactly four ports: `a`, `b`, `op` (inputs, 32/32/4
bits) and `result` (output, 32 bits).  There is no `clk` port and no `rst`
port, therefore no clock is started and no reset is driven.  Determinism comes
from driving all three inputs to fully specified values before `result` is
read; the component holds no state, so no settling sequence beyond the
combinational propagation delay is required.

No RV32I instruction word is consumed by this component: `alu` sees only the
private 4-bit selector `op`, so no instruction assembly is involved here.
"""

import cocotb
from cocotb.triggers import Timer


def ref_sub(a: int, b: int) -> int:
    """Reference model for SUB: (a - b) reduced modulo 2**32, no flags."""
    return (a - b) % (1 << 32)


@cocotb.test()
async def test_alu_sub_selector(dut):
    # Fixed, distinguishable operands.  a = 0x8000000E has the sign bit set and
    # differs from b = 0x00000003 in both magnitude and sign interpretation, so
    # the difference is neither trivial nor symmetric under operand exchange.
    a_val = 0x8000000E
    b_val = 0x00000003

    # SUB selector: op(2 downto 0) = "000" (ADD/SUB class) with op(3) = '1'.
    op_val = 0x8

    # Drive every declared input port to a known value before reading anything.
    dut.a.value = a_val
    dut.b.value = b_val
    dut.op.value = op_val

    # Purely combinational: let the result settle before reading it.
    await Timer(1, unit="ns")

    expected = ref_sub(a_val, b_val)  # 0x8000000E - 0x00000003 = 0x8000000B
    observed = int(dut.result.value)

    # Exact equality on all 32 bits of `result`.  (ADD at the same class would
    # yield 0x80000011; that operation is witnessed elsewhere and is deliberately
    # not re-checked here -- this test observes only the SUB selector.)
    assert observed == expected, (
        f"expected result 0x{expected:08X} for SUB with a=0x{a_val:08X}, "
        f"b=0x{b_val:08X}, op=0x{op_val:X}, observed 0x{observed:08X}"
    )
