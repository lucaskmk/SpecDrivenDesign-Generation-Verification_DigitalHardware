import cocotb
from cocotb.triggers import Timer


# Combinational settle check point, as defined in the alu timing contract.
SETTLE_NS = 1

# alu_op selector for SUB (private encoding of alu, see the Operations table).
ALU_OP_SUB = 0x1
ALU_OP_ADD = 0x0
ALU_OP_XOR = 0x5

MASK32 = 0xFFFFFFFF

# Scenario: unsigned, non-zero operands with a strictly greater than b,
# no borrow out of bit 31, and a positive difference that is neither
# a + b nor a xor b for the same operands.
OP_A = 0x00005A7E
OP_B = 0x00001C35
EXPECTED_SUB = 0x00003E49


@cocotb.test()
async def test_alu_sub_nonwrapping_positive(dut):
    # Drive every input of the alu entity to a known value (no clock, no reset).
    dut.a.value = OP_A
    dut.b.value = OP_B
    dut.alu_op.value = ALU_OP_SUB

    # Settle check point: 1 ns after the last input change.
    await Timer(SETTLE_NS, unit="ns")

    got_bits = str(dut.result.value)
    assert set(got_bits) <= {"0", "1"}, (
        f"SUB result must contain only 0/1 bits, observed bits {got_bits}"
    )

    got = int(dut.result.value)

    # Ordering sanity for the scenario: a > b, so the subtraction does not wrap.
    assert OP_A > OP_B, "scenario requires a strictly greater than b"

    # Primary public observation: result equals (a - b) mod 2^32.
    assert got == EXPECTED_SUB, (
        f"SUB expected 0x{EXPECTED_SUB:08X}, observed 0x{got:08X}"
    )

    # Distinguish SUB from ADD and XOR for the same operands.
    add_value = (OP_A + OP_B) & MASK32
    xor_value = OP_A ^ OP_B
    assert got != add_value, (
        f"SUB result 0x{got:08X} must differ from ADD 0x{add_value:08X}"
    )
    assert got != xor_value, (
        f"SUB result 0x{got:08X} must differ from XOR 0x{xor_value:08X}"
    )
    assert got == ((OP_A - OP_B) & MASK32), (
        f"SUB reference mismatch: expected 0x{(OP_A - OP_B) & MASK32:08X}, "
        f"observed 0x{got:08X}"
    )
