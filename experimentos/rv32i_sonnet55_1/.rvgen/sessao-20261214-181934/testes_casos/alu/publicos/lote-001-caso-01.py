import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF

# Private alu_op codes (hex) from the alu contract
ALU_ADD = 0x0
ALU_SUB = 0x1


@cocotb.test()
async def test_alu_sub_selector_differs_from_add(dut):
    """With a=5 and b=3 held unchanged, selecting SUB gives (a - b) mod 2^32."""
    a_val = 0x00000005
    b_val = 0x00000003

    # Independent references computed in the test
    expected_add = (a_val + b_val) & MASK32
    expected_sub = (a_val - b_val) & MASK32

    # Setup checks on the reference values
    assert expected_add == 0x00000008, (
        f"reference ADD: expected 0x00000008, computed 0x{expected_add:08X}"
    )
    assert expected_sub == 0x00000002, (
        f"reference SUB: expected 0x00000002, computed 0x{expected_sub:08X}"
    )
    assert expected_sub != expected_add, (
        f"SUB expectation 0x{expected_sub:08X} must differ from "
        f"ADD expectation 0x{expected_add:08X}"
    )

    # Drive every input to a known value (alu has no clk or rst port)
    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = ALU_SUB

    # Let the combinational logic settle before sampling
    await Timer(1, unit="ns")

    observed = int(dut.result.value)

    assert observed == expected_sub, (
        f"SUB alu_op=0x{ALU_SUB:X} a=0x{a_val:08X} b=0x{b_val:08X}: "
        f"expected result=0x{expected_sub:08X}, observed 0x{observed:08X}"
    )
    assert observed != expected_add, (
        f"SUB alu_op=0x{ALU_SUB:X} a=0x{a_val:08X} b=0x{b_val:08X}: "
        f"result must differ from ADD expectation 0x{expected_add:08X}, "
        f"observed 0x{observed:08X}"
    )
