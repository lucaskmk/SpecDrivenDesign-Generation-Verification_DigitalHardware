import cocotb
from cocotb.triggers import Timer

# ADD encoding for the ALU opcode selector (alu_op = "0000").
ADD_OP = 0x0


@cocotb.test()
async def test_alu_zero_tracks_zero_result(dut):
    """`zero` is '1' exactly when `result` is 0x00000000, even for unequal operands.

    Focal behavior: the `zero` flag is derived from `result`, not from operand
    equality. With ADD selected, the operands 0xFFFFFFFF and 0x00000001 are
    unequal yet their sum wraps modulo 2^32 to exactly 0x00000000, so `zero`
    must read '1'. The ADD/result path is only the support witness here.
    """
    a_val = 0xFFFFFFFF
    b_val = 0x00000001

    # Support stimulus path: drive the public inputs and let the purely
    # combinational ALU settle.
    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = ADD_OP
    await Timer(1, unit="ns")

    # Observe both public outputs at the same observation point.
    result_val = int(dut.result.value)
    zero_str = str(dut.zero.value)

    # Precondition: the operands are deliberately unequal, so `zero` cannot be
    # an operand-equality flag.
    assert a_val != b_val, (
        f"stimulus precondition: operands must be unequal, "
        f"got a=0x{a_val:08X} b=0x{b_val:08X}"
    )

    # The wrapped sum is exactly zero.
    assert result_val == 0x00000000, (
        f"ADD wrap: expected result 0x00000000, observed 0x{result_val:08X}"
    )

    # `zero` must be a defined logic value, never undriven or unknown.
    assert zero_str in ("0", "1"), (
        f"zero must be exactly '0' or '1' after the propagation delay, "
        f"observed '{zero_str}'"
    )

    # `zero` tracks the zero-valued result, not operand equality.
    assert zero_str == "1", (
        f"zero must track result 0x00000000 (operands unequal: "
        f"a=0x{a_val:08X}, b=0x{b_val:08X}), expected zero '1', "
        f"observed '{zero_str}'"
    )
