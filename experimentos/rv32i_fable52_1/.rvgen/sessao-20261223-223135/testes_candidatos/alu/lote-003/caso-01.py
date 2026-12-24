import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF
ALU_SLT = 0x3
ALU_SLTU = 0x4
OP_NAMES = {ALU_SLT: "SLT", ALU_SLTU: "SLTU"}

# (class, a, b, contract SLT value, contract SLTU value)
COMPARISON_VECTORS = [
    # Mixed-sign pairs: SLT and SLTU give opposite answers.
    ("mixed_sign", 0xFFFFFFFF, 0x00000001, 0x00000001, 0x00000000),
    ("mixed_sign", 0x00000001, 0xFFFFFFFF, 0x00000000, 0x00000001),
    ("mixed_sign", 0x80000000, 0x7FFFFFFF, 0x00000001, 0x00000000),
    ("mixed_sign", 0x7FFFFFFF, 0x80000000, 0x00000000, 0x00000001),
    # Same-sign pairs: SLT and SLTU agree.
    ("same_sign", 0x00000001, 0x00000002, 0x00000001, 0x00000001),
    ("same_sign", 0x00000002, 0x00000001, 0x00000000, 0x00000000),
    ("same_sign", 0xFFFFFFFE, 0xFFFFFFFF, 0x00000001, 0x00000001),
    ("same_sign", 0xFFFFFFFF, 0xFFFFFFFE, 0x00000000, 0x00000000),
    # Equal operands: strict comparison gives zero for both.
    ("equal", 0x00000000, 0x00000000, 0x00000000, 0x00000000),
    ("equal", 0x80000000, 0x80000000, 0x00000000, 0x00000000),
    ("equal", 0xFFFFFFFF, 0xFFFFFFFF, 0x00000000, 0x00000000),
    # Signed-overflow pairs: the wrapped difference has a misleading sign.
    ("signed_overflow", 0x80000000, 0x00000001, 0x00000001, 0x00000000),
    ("signed_overflow", 0x7FFFFFFF, 0xFFFFFFFF, 0x00000000, 0x00000001),
]


def to_signed32(value):
    """Two's-complement signed value of a 32-bit pattern."""
    value &= MASK32
    return value - 0x100000000 if value & 0x80000000 else value


def reference(alu_op, a, b):
    """Contract reference model for the two comparison selector codes."""
    if alu_op == ALU_SLT:
        return 0x00000001 if to_signed32(a) < to_signed32(b) else 0x00000000
    return 0x00000001 if (a & MASK32) < (b & MASK32) else 0x00000000


async def apply_and_sample(dut, a, b, alu_op):
    """Drive one vector, wait the settling time and return a resolved result."""
    dut.a.value = a & MASK32
    dut.b.value = b & MASK32
    dut.alu_op.value = alu_op & 0xF

    await Timer(1, unit="ns")

    value = dut.result.value
    assert value.is_resolvable, (
        f"{OP_NAMES[alu_op]} a=0x{a:08X} b=0x{b:08X} alu_op=0x{alu_op:X}: "
        f"expected a fully resolved 32-bit result, observed {value}"
    )
    return int(value)


@cocotb.test()
async def test_alu_comparison_signedness(dut):
    """SLT compares as signed, SLTU as unsigned; result is exactly 0x1 or 0x0."""
    # Known defined values on every input before the first read.
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.alu_op.value = ALU_SLT
    await Timer(1, unit="ns")

    for kind, a, b, slt_expected, sltu_expected in COMPARISON_VECTORS:
        # Self-check of the table against the contract reference model.
        assert reference(ALU_SLT, a, b) == slt_expected, (
            f"table error SLT a=0x{a:08X} b=0x{b:08X}: "
            f"listed 0x{slt_expected:08X}, "
            f"reference 0x{reference(ALU_SLT, a, b):08X}"
        )
        assert reference(ALU_SLTU, a, b) == sltu_expected, (
            f"table error SLTU a=0x{a:08X} b=0x{b:08X}: "
            f"listed 0x{sltu_expected:08X}, "
            f"reference 0x{reference(ALU_SLTU, a, b):08X}"
        )

        # Class properties stated by the contract for the listed pairs.
        sign_differs = ((a ^ b) & 0x80000000) != 0
        assert (slt_expected != sltu_expected) == sign_differs, (
            f"table error a=0x{a:08X} b=0x{b:08X}: SLT 0x{slt_expected:08X} "
            f"and SLTU 0x{sltu_expected:08X} must differ exactly when the "
            f"sign bits differ"
        )
        if kind == "mixed_sign":
            assert slt_expected != sltu_expected, (
                f"table error a=0x{a:08X} b=0x{b:08X}: mixed-sign pair must "
                f"have opposite SLT/SLTU values"
            )
        if kind == "equal":
            assert slt_expected == 0x00000000 and sltu_expected == 0x00000000, (
                f"table error a=0x{a:08X} b=0x{b:08X}: equal operands must "
                f"give 0x00000000 for both operations"
            )

        for alu_op, expected in ((ALU_SLT, slt_expected), (ALU_SLTU, sltu_expected)):
            observed = await apply_and_sample(dut, a, b, alu_op)
            assert observed == expected, (
                f"{OP_NAMES[alu_op]} ({kind}) a=0x{a:08X} b=0x{b:08X} "
                f"alu_op=0x{alu_op:X}: expected 0x{expected:08X}, "
                f"observed 0x{observed:08X}"
            )
