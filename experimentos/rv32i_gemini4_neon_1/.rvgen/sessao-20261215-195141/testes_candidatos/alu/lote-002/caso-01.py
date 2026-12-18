import cocotb
from cocotb.triggers import Timer

ALU_ADD = 0x0
ALU_SUB = 0x8


async def _check_result(dut, expected, label):
    await Timer(1, unit="ns")
    observed = int(dut.result.value)
    alu_op = int(dut.alu_op.value)
    op_a = int(dut.op_a.value)
    op_b = int(dut.op_b.value)
    assert observed == expected, (
        f"{label} (alu_op=0x{alu_op:X}, op_a=0x{op_a:08X}, op_b=0x{op_b:08X}): "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )
    return observed


@cocotb.test()
async def test_alu_add_sub_modular_wraparound(dut):
    """Verify modular 32-bit ADD and SUB carry/borrow propagation, wrap-around, and ordering."""
    # Operator distinction: hold operands fixed and toggle only alu_op between ADD (0x0) and SUB (0x8).
    dut.op_a.value = 0x00000010
    dut.op_b.value = 0x00000003
    dut.alu_op.value = ALU_ADD
    add_result = await _check_result(dut, 0x00000013, "ADD non-wrapping")

    dut.alu_op.value = ALU_SUB
    sub_result = await _check_result(dut, 0x0000000D, "SUB non-wrapping")
    assert add_result != sub_result, (
        f"ADD and SUB produced identical results for fixed operands "
        f"(op_a=0x00000010, op_b=0x00000003): 0x{add_result:08X}"
    )

    # Operand ordering under SUB: swap op_a and op_b with alu_op held at SUB (0x8).
    dut.op_a.value = 0x00000003
    dut.op_b.value = 0x00000010
    await _check_result(dut, 0xFFFFFFF3, "SUB swapped operand ordering")

    # ADD carry propagation across halfword and sign boundaries and modular 32-bit wrap-around.
    add_cases = [
        (0x0000FFFF, 0x00000001, 0x00010000, "ADD halfword carry propagation"),
        (0x7FFFFFFF, 0x00000001, 0x80000000, "ADD sign-boundary carry / signed positive overflow"),
        (0xFFFFFFFF, 0x00000001, 0x00000000, "ADD unsigned wrap-around"),
        (0x80000000, 0x80000000, 0x00000000, "ADD signed negative overflow"),
    ]
    dut.alu_op.value = ALU_ADD
    for op_a, op_b, expected, label in add_cases:
        dut.op_a.value = op_a
        dut.op_b.value = op_b
        await _check_result(dut, expected, label)

    # SUB borrow propagation, unsigned/signed wrap-around boundaries, and zero self-cancellation.
    sub_cases = [
        (0x00010000, 0x00000001, 0x0000FFFF, "SUB halfword borrow propagation"),
        (0x00000000, 0x00000001, 0xFFFFFFFF, "SUB unsigned borrow wrap-around"),
        (0x80000000, 0x00000001, 0x7FFFFFFF, "SUB sign-boundary borrow / signed underflow"),
        (0x7FFFFFFF, 0xFFFFFFFF, 0x80000000, "SUB signed overflow"),
        (0xA5A55A5A, 0xA5A55A5A, 0x00000000, "SUB equal-operand self-cancellation"),
    ]
    dut.alu_op.value = ALU_SUB
    for op_a, op_b, expected, label in sub_cases:
        dut.op_a.value = op_a
        dut.op_b.value = op_b
        await _check_result(dut, expected, label)
