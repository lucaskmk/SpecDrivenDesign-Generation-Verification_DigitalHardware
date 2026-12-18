import cocotb
from cocotb.triggers import Timer

# Focal operation: AND selector (alu_op = 0b1001).
ALU_OP_AND = 0x9

# Mixed-overlap operand pair. Its bit lanes include positions set in both
# operands, in only one operand, and in neither. It differs from the T1 and
# XOR/OR witness operands (0xF0000003, 0x00000006).
OPERAND_A = 0x3C5A96F1
OPERAND_B = 0xA6C3E4B9

# Reference values, computed from the operands above.
EXPECTED_AND = 0x244284B1   # a & b
OPERAND_A_ADD = 0xE31E7BAA  # a + b, used only to show the expected value is distinct
XOR_RESULT = 0x9A997248     # a ^ b, used only to show the expected value is distinct
OR_RESULT = 0xBEDBF6F9      # a | b, used only to show the expected value is distinct


def reference_and(a: int, b: int) -> int:
    """Bitwise AND of two 32-bit unsigned values, modulo 2^32."""
    return (a & b) & 0xFFFFFFFF


@cocotb.test()
async def test_alu_and_mixed_overlap_bit_intersection(dut):
    # Self-check of the reference model and the chosen witness values.
    assert reference_and(OPERAND_A, OPERAND_B) == EXPECTED_AND, (
        f"reference AND expected 0x{EXPECTED_AND:08X}, "
        f"computed 0x{reference_and(OPERAND_A, OPERAND_B):08X}"
    )
    for other, name in ((OPERAND_A, "a"), (OPERAND_B, "b"),
                        (XOR_RESULT, "XOR"), (OR_RESULT, "OR"),
                        (OPERAND_A_ADD, "ADD")):
        assert EXPECTED_AND != other, (
            f"AND expected 0x{EXPECTED_AND:08X} must differ from {name} "
            f"0x{other:08X}"
        )

    # Drive every input of the alu entity to a known value (combinational, no clock).
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.alu_op.value = ALU_OP_AND

    # Settle check point: 1 ns after the last input change.
    await Timer(1, unit="ns")

    # The result must contain only resolved '0'/'1' bits.
    bits = str(dut.result.value)
    assert all(c in "01" for c in bits), (
        f"AND result contains non-binary bits, expected only 0/1 for "
        f"0x{EXPECTED_AND:08X}"
    )

    got = int(dut.result.value)
    assert got == EXPECTED_AND, (
        f"AND of a=0x{OPERAND_A:08X} and b=0x{OPERAND_B:08X}: "
        f"expected 0x{EXPECTED_AND:08X}, observed 0x{got:08X}"
    )
