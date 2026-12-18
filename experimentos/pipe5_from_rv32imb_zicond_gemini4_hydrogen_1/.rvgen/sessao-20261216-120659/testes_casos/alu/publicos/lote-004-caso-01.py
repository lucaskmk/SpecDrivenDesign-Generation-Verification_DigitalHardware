import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_bitwise_or(dut):
    """Verify combinational bitwise OR across all four two-bit input combinations."""
    alu_op_or = 0x08

    # Byte 3: (0, 0), Byte 2: (0, 1), Byte 1: (1, 0), Byte 0: (1, 1)
    a_val = 0x0000FFFF
    b_val = 0x00FF00FF

    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = alu_op_or

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = (a_val | b_val) & 0xFFFFFFFF

    assert observed == expected, (
        f"OR mismatch for a=0x{a_val:08X}, b=0x{b_val:08X}, alu_op=0x{alu_op_or:02X}: "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )

    and_val = a_val & b_val
    add_val = (a_val + b_val) & 0xFFFFFFFF
    sub_val = (a_val - b_val) & 0xFFFFFFFF

    assert observed != a_val, (
        f"OR output 0x{observed:08X} must be distinct from operand a 0x{a_val:08X}"
    )
    assert observed != b_val, (
        f"OR output 0x{observed:08X} must be distinct from operand b (PASS_B) 0x{b_val:08X}"
    )
    assert observed != and_val, (
        f"OR output 0x{observed:08X} must be distinct from AND 0x{and_val:08X}"
    )
    assert observed != add_val, (
        f"OR output 0x{observed:08X} must be distinct from ADD 0x{add_val:08X}"
    )
    assert observed != sub_val, (
        f"OR output 0x{observed:08X} must be distinct from SUB 0x{sub_val:08X}"
    )
