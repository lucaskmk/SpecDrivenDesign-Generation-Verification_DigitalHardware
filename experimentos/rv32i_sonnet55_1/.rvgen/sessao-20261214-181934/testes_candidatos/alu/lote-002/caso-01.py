import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF
ALU_OP_XOR = 0x5  # private alu_op encoding for XOR (0101)


@cocotb.test()
async def test_alu_xor_bitwise(dut):
    """XOR selector: result is the per-bit exclusive-or of a and b."""
    # Operands with partly overlapping and partly differing bit patterns.
    a_val = 0xF0F0F0F0
    b_val = 0xFF00FF00

    # Independent reference values computed with Python integer operations.
    ref_xor = (a_val ^ b_val) & MASK32
    ref_or = (a_val | b_val) & MASK32
    ref_and = (a_val & b_val) & MASK32
    ref_add = (a_val + b_val) & MASK32
    ref_sub = (a_val - b_val) & MASK32

    # Sanity-check the expected XOR value.
    assert ref_xor == 0x0FF00FF0, (
        f"setup: expected XOR reference 0x0FF00FF0, computed 0x{ref_xor:08X}"
    )

    # The setup must guarantee that the five expectations are pairwise distinct.
    refs = {
        "XOR": ref_xor,
        "OR": ref_or,
        "AND": ref_and,
        "ADD": ref_add,
        "SUB": ref_sub,
    }
    names = list(refs.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            assert refs[names[i]] != refs[names[j]], (
                f"setup: reference values of {names[i]} and {names[j]} are not "
                f"distinct: both 0x{refs[names[i]]:08X}"
            )

    # Drive every input to a known value (alu has no clk or rst port).
    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = ALU_OP_XOR

    # Let the combinational logic settle before sampling.
    await Timer(1, unit="ns")

    observed = int(dut.result.value)

    assert observed == ref_xor, (
        f"XOR alu_op=0x{ALU_OP_XOR:X} a=0x{a_val:08X} b=0x{b_val:08X}: "
        f"expected result=0x{ref_xor:08X}, observed 0x{observed:08X}"
    )

    # The XOR result must differ from what the other functions would give.
    for name in ("OR", "AND", "ADD", "SUB"):
        assert observed != refs[name], (
            f"XOR alu_op=0x{ALU_OP_XOR:X} a=0x{a_val:08X} b=0x{b_val:08X}: "
            f"observed 0x{observed:08X} must differ from {name} value "
            f"0x{refs[name]:08X}"
        )
