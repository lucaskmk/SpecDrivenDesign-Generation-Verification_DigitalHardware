import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF


@cocotb.test()
async def test_alu_or_selector(dut):
    """With a and b fixed, alu_op = OR (0x8) yields the per-bit inclusive-or."""
    a_val = 0xF0F0F0F0
    b_val = 0xFF00FF00
    op_or = 0x8

    # Independent references computed from the operands
    ref_or = (a_val | b_val) & MASK32
    ref_xor = (a_val ^ b_val) & MASK32
    ref_and = (a_val & b_val) & MASK32
    ref_add = (a_val + b_val) & MASK32
    ref_sub = (a_val - b_val) & MASK32

    # Sanity checks of the references against the plan values
    assert ref_or == 0xFFF0FFF0, (
        f"setup: OR reference expected 0xFFF0FFF0, computed 0x{ref_or:08X}"
    )
    assert ref_xor == 0x0FF00FF0, (
        f"setup: XOR reference expected 0x0FF00FF0, computed 0x{ref_xor:08X}"
    )
    assert ref_and == 0xF000F000, (
        f"setup: AND reference expected 0xF000F000, computed 0x{ref_and:08X}"
    )

    # The five references must be pairwise distinct
    refs = {
        "OR": ref_or,
        "XOR": ref_xor,
        "AND": ref_and,
        "ADD": ref_add,
        "SUB": ref_sub,
    }
    names = list(refs.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            assert refs[names[i]] != refs[names[j]], (
                f"setup: references {names[i]} and {names[j]} are not distinct: "
                f"both 0x{refs[names[i]]:08X}"
            )

    # Drive all inputs with known 0/1 values
    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = op_or

    # Let the combinational logic settle before sampling
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == ref_or, (
        f"OR alu_op=0x{op_or:X} a=0x{a_val:08X} b=0x{b_val:08X}: "
        f"expected result=0x{ref_or:08X}, observed 0x{observed:08X}"
    )

    # The observed result must differ from the other functions' references
    for name in ("XOR", "AND", "ADD", "SUB"):
        assert observed != refs[name], (
            f"OR alu_op=0x{op_or:X} a=0x{a_val:08X} b=0x{b_val:08X}: "
            f"result 0x{observed:08X} equals the {name} reference "
            f"0x{refs[name]:08X}; expected OR result 0x{ref_or:08X}"
        )
