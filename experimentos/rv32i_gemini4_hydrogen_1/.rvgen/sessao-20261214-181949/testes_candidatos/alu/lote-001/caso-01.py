import cocotb
from cocotb.triggers import Timer

ACTIVE_OPS = (
    (0x0, "ADD"),
    (0x1, "SLL"),
    (0x2, "SLT"),
    (0x3, "SLTU"),
    (0x4, "XOR"),
    (0x5, "SRL"),
    (0x6, "OR"),
    (0x7, "AND"),
    (0x8, "SUB"),
    (0xD, "SRA"),
    (0xF, "PASS_B"),
)


def _to_signed32(value):
    value &= 0xFFFFFFFF
    return value - 0x100000000 if (value & 0x80000000) else value


def _expected_alu(a, b, alu_op):
    a_u = a & 0xFFFFFFFF
    b_u = b & 0xFFFFFFFF
    shamt = b_u & 0x1F

    if alu_op == 0x0:
        return (a_u + b_u) & 0xFFFFFFFF
    if alu_op == 0x1:
        return (a_u << shamt) & 0xFFFFFFFF
    if alu_op == 0x2:
        return 0x00000001 if _to_signed32(a_u) < _to_signed32(b_u) else 0x00000000
    if alu_op == 0x3:
        return 0x00000001 if a_u < b_u else 0x00000000
    if alu_op == 0x4:
        return a_u ^ b_u
    if alu_op == 0x5:
        return a_u >> shamt
    if alu_op == 0x6:
        return a_u | b_u
    if alu_op == 0x7:
        return a_u & b_u
    if alu_op == 0x8:
        return (a_u - b_u) & 0xFFFFFFFF
    if alu_op == 0xD:
        return (_to_signed32(a_u) >> shamt) & 0xFFFFFFFF
    if alu_op == 0xF:
        return b_u
    raise ValueError(f"Unexpected alu_op: 0x{alu_op:X}")


@cocotb.test()
async def test_alu_active_op_selection(dut):
    """Verify alu_op decoding and selection across all active RV32I operations."""
    operand_pairs = (
        ("primary", 0x80000106, 0x00000007),
        ("complementary", 0x00000106, 0x80000007),
    )

    for pair_label, a_val, b_val in operand_pairs:
        dut.a.value = a_val
        dut.b.value = b_val
        for op_code, op_name in ACTIVE_OPS:
            dut.alu_op.value = op_code
            await Timer(1, unit="ns")

            observed = int(dut.result.value)
            expected = _expected_alu(a_val, b_val, op_code)
            assert observed == expected, (
                f"{pair_label} pair {op_name} (alu_op=0x{op_code:X}, "
                f"a=0x{a_val:08X}, b=0x{b_val:08X}) mismatch: "
                f"expected 0x{expected:08X}, got 0x{observed:08X}"
            )
