import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def undefined_alu_op_forces_zero_result(dut):
    """An undefined alu_op code gives zero for operands with a nonzero ADD result."""
    a = 0x80F0A5C3
    b = 0x7F0F3C64
    op_add = 0x0
    op_undefined = 0x9
    expected_add = 0xFFFFE227
    expected_undefined = 0x00000000

    # Support: a defined operation gives a nonzero result with these operands.
    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = op_add
    await Timer(1, unit="ns")

    assert dut.result.value == expected_add, (
        f"alu_op=0x{op_add:X} a=0x{a:08X} b=0x{b:08X}: "
        f"expected 0x{expected_add:08X}, observed {dut.result.value}"
    )

    # Focal: only the selector changes, to an undefined code.
    dut.alu_op.value = op_undefined
    await Timer(1, unit="ns")

    assert dut.result.value == expected_undefined, (
        f"alu_op=0x{op_undefined:X} a=0x{a:08X} b=0x{b:08X}: "
        f"expected 0x{expected_undefined:08X}, observed {dut.result.value}"
    )
