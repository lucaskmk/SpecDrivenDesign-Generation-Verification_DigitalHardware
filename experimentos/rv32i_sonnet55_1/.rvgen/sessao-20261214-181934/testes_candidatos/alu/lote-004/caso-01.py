import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF

# alu_op codes from the component contract
ALU_ADD = 0x0
ALU_SUB = 0x1
ALU_XOR = 0x5
ALU_OR = 0x8
ALU_AND = 0x9


@cocotb.test()
async def test_alu_and_selector_bitwise(dut):
    """alu_op = AND (0x9) gives the per-bit AND of a and b.

    Operand pair is the section 4 pair: a = 0xF0F0F0F0, b = 0xFF00FF00.
    Only alu_op changes between the initial state and the sampled state.
    """
    a = 0xF0F0F0F0
    b = 0xFF00FF00

    # Independent reference values computed from the operands
    ref_and = (a & b) & MASK32
    ref_xor = (a ^ b) & MASK32
    ref_or = (a | b) & MASK32
    ref_add = (a + b) & MASK32
    ref_sub = (a - b) & MASK32

    # Sanity check of the hand-derived section 4 values
    assert ref_and == 0xF000F000, (
        f"reference AND mismatch: expected 0xF000F000, got 0x{ref_and:08X}"
    )
    assert ref_xor == 0x0FF00FF0, (
        f"reference XOR mismatch: expected 0x0FF00FF0, got 0x{ref_xor:08X}"
    )
    assert ref_or == 0xFFF0FFF0, (
        f"reference OR mismatch: expected 0xFFF0FFF0, got 0x{ref_or:08X}"
    )

    # Setup: the five reference values must be pairwise distinct
    refs = {
        "AND": ref_and,
        "XOR": ref_xor,
        "OR": ref_or,
        "ADD": ref_add,
        "SUB": ref_sub,
    }
    names = list(refs.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            assert refs[names[i]] != refs[names[j]], (
                f"reference values not distinct: {names[i]}=0x{refs[names[i]]:08X} "
                f"equals {names[j]}=0x{refs[names[j]]:08X} for a=0x{a:08X} b=0x{b:08X}"
            )

    # Initialize all inputs to known 0/1 values (alu has no clk or rst).
    # Start with a different selector so that selecting AND is an actual change.
    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = ALU_ADD
    await Timer(1, unit="ns")

    # Drive only alu_op to AND; a and b stay unchanged
    dut.alu_op.value = ALU_AND
    await Timer(1, unit="ns")

    observed = int(dut.result.value)

    assert observed == ref_and, (
        f"AND alu_op=0x{ALU_AND:X} a=0x{a:08X} b=0x{b:08X}: "
        f"expected result=0x{ref_and:08X}, observed 0x{observed:08X}"
    )

    # The observed result must differ from every other reference result
    for name in ("XOR", "OR", "ADD", "SUB"):
        other = refs[name]
        assert observed != other, (
            f"AND alu_op=0x{ALU_AND:X} a=0x{a:08X} b=0x{b:08X}: "
            f"expected result=0x{ref_and:08X} (different from {name}=0x{other:08X}), "
            f"observed 0x{observed:08X}"
        )
