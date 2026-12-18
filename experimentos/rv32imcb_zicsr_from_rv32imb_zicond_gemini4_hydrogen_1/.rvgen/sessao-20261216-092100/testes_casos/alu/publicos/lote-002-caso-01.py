import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_sub(dut):
    """Verify combinational SUB operation on alu with unsigned a > b."""
    a_val = 0x12345678
    b_val = 0x01020304
    alu_op_sub = 0x01

    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = alu_op_sub

    await Timer(1, unit="ns")

    expected_sub = (a_val - b_val) & 0xFFFFFFFF
    add_sum = (a_val + b_val) & 0xFFFFFFFF
    observed = int(dut.result.value)

    assert observed == expected_sub, (
        f"SUB mismatch for a=0x{a_val:08X}, b=0x{b_val:08X}, alu_op=0x{alu_op_sub:02X}: "
        f"expected 0x{expected_sub:08X}, got 0x{observed:08X}"
    )
    assert observed != add_sum, (
        f"SUB output must differ from ADD sum 0x{add_sum:08X}, got 0x{observed:08X}"
    )
    assert observed != b_val, (
        f"SUB output must differ from operand b 0x{b_val:08X}, got 0x{observed:08X}"
    )
