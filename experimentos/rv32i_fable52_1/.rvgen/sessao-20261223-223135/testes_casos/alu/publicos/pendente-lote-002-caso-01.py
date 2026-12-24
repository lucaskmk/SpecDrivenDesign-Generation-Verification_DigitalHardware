import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

ALU_OP_ADD = 0x0
ALU_OP_SUB = 0x1

OP_NAMES = {
    ALU_OP_ADD: "ADD",
    ALU_OP_SUB: "SUB",
}


def reference_model(a, b, alu_op):
    """Masked 32-bit reference for the ADD and SUB codes only."""
    if alu_op == ALU_OP_ADD:
        return (a + b) & MASK32
    if alu_op == ALU_OP_SUB:
        return (a - b) & MASK32
    raise ValueError(f"alu_op 0x{alu_op:X} is outside the scope of this test")


def is_fully_resolved(value):
    """Return True when every bit of the sampled value is a plain 0 or 1."""
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


# (alu_op, a, b, contract-stated expected value, description)
WRAP_VECTORS = [
    # ADD: carry out of bit 31 is discarded
    (ALU_OP_ADD, 0xFFFFFFFF, 0x00000001, 0x00000000,
     "all-ones plus one wraps to zero"),
    # ADD: carry into the sign bit is not treated specially
    (ALU_OP_ADD, 0x7FFFFFFF, 0x00000001, 0x80000000,
     "largest positive plus one gives most negative pattern"),
    # ADD: carry ripples across byte-group boundaries
    (ALU_OP_ADD, 0x0000FFFF, 0x00000001, 0x00010000,
     "carry ripples through the low 16 bits"),
    (ALU_OP_ADD, 0x00FFFFFF, 0x00000001, 0x01000000,
     "carry ripples through the low 24 bits"),
    # SUB: borrow below zero is discarded
    (ALU_OP_SUB, 0x00000000, 0x00000001, 0xFFFFFFFF,
     "zero minus one wraps to all-ones"),
    # SUB: borrow out of the sign bit is not treated specially
    (ALU_OP_SUB, 0x80000000, 0x00000001, 0x7FFFFFFF,
     "most negative minus one gives largest positive pattern"),
    # SUB: operand minus itself
    (ALU_OP_SUB, 0xA5C3F00F, 0xA5C3F00F, 0x00000000,
     "operand minus itself gives zero"),
    # SUB: borrow ripples downward across byte-group boundaries
    (ALU_OP_SUB, 0x00010000, 0x00000001, 0x0000FFFF,
     "borrow ripples down through the low 16 bits"),
    # Identity vectors with a non-symmetric operand
    (ALU_OP_ADD, 0xA5C3F00F, 0x00000000, 0xA5C3F00F,
     "operand plus zero is unchanged"),
    (ALU_OP_SUB, 0xA5C3F00F, 0x00000000, 0xA5C3F00F,
     "operand minus zero is unchanged"),
]


@cocotb.test()
async def test_alu_add_sub_wraparound(dut):
    """ADD and SUB results are reduced modulo 2^32 with full carry/borrow ripple."""
    # Initialize every input port to a known value before the first read.
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.alu_op.value = ALU_OP_ADD
    await Timer(1, unit="ns")

    for alu_op, a, b, stated, description in WRAP_VECTORS:
        name = OP_NAMES[alu_op]
        expected = reference_model(a, b, alu_op)

        # Sanity check of the test itself: the reference model must agree with
        # the value stated in the contract for this vector.
        assert expected == stated, (
            f"{name} reference mismatch ({description}): "
            f"a=0x{a:08X} b=0x{b:08X} alu_op=0x{alu_op:X}: "
            f"contract value 0x{stated:08X}, model value 0x{expected:08X}"
        )

        dut.a.value = a & MASK32
        dut.b.value = b & MASK32
        dut.alu_op.value = alu_op

        await Timer(1, unit="ns")

        value = dut.result.value
        assert is_fully_resolved(value), (
            f"{name} ({description}): a=0x{a:08X} b=0x{b:08X} "
            f"alu_op=0x{alu_op:X}: expected 0x{expected:08X}, "
            f"observed unresolved result {value}"
        )

        observed = int(value)
        assert observed == expected, (
            f"{name} ({description}): a=0x{a:08X} b=0x{b:08X} "
            f"alu_op=0x{alu_op:X}: expected 0x{expected:08X}, "
            f"observed 0x{observed:08X}"
        )
