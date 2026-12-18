import cocotb
from cocotb.triggers import Timer


# Private alu_op encoding for XOR (see the alu operation table).
ALU_OP_XOR = 0x5

# Non-zero operands whose set bits partly coincide and partly differ.
OPERAND_A = 0x0F0F00FF
OPERAND_B = 0x00FF0F3C

# Reference value: bitwise exclusive-or of the driven operands.
EXPECTED_XOR = 0x0FF00FC3


@cocotb.test()
async def test_alu_xor_both_operands_nonzero(dut):
    # Initialize every input of the alu entity (combinational, no clock, no reset).
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.alu_op.value = 0x0
    await Timer(1, unit="ns")

    # Focal stimulus: XOR selected, both operands non-zero with mixed bit overlap.
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.alu_op.value = ALU_OP_XOR

    # Settle check point: 1 ns after the last input change.
    await Timer(1, unit="ns")

    # The vector must not be trivially satisfied by a pass-through or by ADD.
    reference_add = (OPERAND_A + OPERAND_B) & 0xFFFFFFFF
    assert EXPECTED_XOR != OPERAND_A, (
        f"XOR witness invalid: expected differs from a=0x{OPERAND_A:08X}"
    )
    assert EXPECTED_XOR != OPERAND_B, (
        f"XOR witness invalid: expected differs from b=0x{OPERAND_B:08X}"
    )
    assert EXPECTED_XOR != reference_add, (
        f"XOR witness invalid: expected differs from a+b=0x{reference_add:08X}"
    )

    result_str = str(dut.result.value)
    assert all(c in "01" for c in result_str), (
        f"XOR result must contain only '0'/'1' bits, observed {result_str}"
    )

    got = int(dut.result.value)
    assert got == EXPECTED_XOR, (
        f"XOR of a=0x{OPERAND_A:08X} and b=0x{OPERAND_B:08X}: "
        f"expected 0x{EXPECTED_XOR:08X}, observed 0x{got:08X}"
    )
