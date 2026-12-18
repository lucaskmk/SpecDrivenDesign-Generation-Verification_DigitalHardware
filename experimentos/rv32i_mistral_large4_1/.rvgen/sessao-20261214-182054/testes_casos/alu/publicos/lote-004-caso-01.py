import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def alu_or_witness(dut):
    # Same 32-bit operand patterns as the passing AND witness; only the
    # selector changes to the normative OR code.
    a_val = 0xAAAAAAAA
    b_val = 0x55555555

    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_ctrl.value = 0x3  # OR
    await Timer(1, unit="ns")

    expected_or = a_val | b_val
    expected_and = a_val & b_val
    result = int(dut.result.value)

    assert result == expected_or, (
        f"expected OR result 0x{expected_or:08X}, got 0x{result:08X}"
    )
    assert result != expected_and, (
        f"OR result must differ from AND result 0x{expected_and:08X}"
    )
    assert int(dut.zero.value) == 0, (
        f"expected zero 0 for nonzero OR result, got {int(dut.zero.value)}"
    )
