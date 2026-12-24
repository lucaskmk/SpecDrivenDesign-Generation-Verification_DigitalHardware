import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def alu_op_change_selects_subtraction(dut):
    """Changing only alu_op from ADD to SUB changes result from a + b to a - b."""
    op_add = 0x0
    op_sub = 0x8

    # a > b, both non-zero: no borrow and no signed overflow.
    a = 0x12345678
    b = 0x01020304
    expected_sum = 0x1336597C
    expected_difference = 0x11325374

    def check(op, expected):
        observed = dut.result.value
        assert observed == expected, (
            f"alu_op=0x{op:X} a=0x{a:08X} b=0x{b:08X}: "
            f"expected 0x{expected:08X}, observed {observed}"
        )

    # Support observation: ADD with all inputs driven to known values.
    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = op_add
    await Timer(1, unit="ns")
    check(op_add, expected_sum)

    # Focal stimulus: only the selector changes; the operands stay constant.
    dut.alu_op.value = op_sub
    await Timer(1, unit="ns")
    check(op_sub, expected_difference)
