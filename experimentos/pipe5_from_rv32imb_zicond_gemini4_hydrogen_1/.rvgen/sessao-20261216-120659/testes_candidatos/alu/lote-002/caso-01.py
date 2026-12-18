import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_sub_modular_borrow(dut):
    """Verify combinational 32-bit modular SUB with borrow wrap-around."""
    alu_op_sub = 0x01

    a_val = 0x12345678
    b_val = 0x87654321
    expected = (a_val - b_val) & 0xFFFFFFFF

    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = alu_op_sub

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"SUB borrow wrap-around mismatch for a=0x{a_val:08X}, b=0x{b_val:08X}, "
        f"alu_op=0x{alu_op_sub:02X}: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
