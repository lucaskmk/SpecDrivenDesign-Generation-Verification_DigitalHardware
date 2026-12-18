import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# rv32_alu is a purely combinational component: it declares no clk and no rst
# port, so this test drives only the declared input ports (operand_a,
# operand_b, operation) and observes only the declared output ports (result,
# equal, less_signed, less_unsigned). No clock edge and no reset are applied.
#
# The component has no RV32I instruction input port, so no instruction word is
# assembled or hand-encoded here; the stimulus uses the defined ADD operation
# encoding from the component contract table.
# ---------------------------------------------------------------------------

# Operation encoding for ADD, per the rv32_alu operation table ("0000").
OP_ADD = 0x0

# Identical, nonzero operands: the same 32-bit pattern on both inputs.
OPERAND_A = 0x12345678
OPERAND_B = 0x12345678


@cocotb.test()
async def test_equal_flag_with_equal_operands(dut):
    """Focal behavior: equal is '1' exactly when operand_a and operand_b have
    identical bit patterns.

    Coverage gap addressed: no public-port assertion established that equal is
    '1'. New factor: equal operands.

    Stimulus: the defined ADD operation (operation = 0x0) with identical
    nonzero operands. All four outputs are checked after combinational
    propagation:
      - equal is '1'
      - less_signed is '0'
      - less_unsigned is '0'
      - result is the exact modulo-2**32 ADD result
    """
    # Drive every declared input port to a known value before any check.
    dut.operand_a.value = OPERAND_A
    dut.operand_b.value = OPERAND_B
    dut.operation.value = OP_ADD

    # Wait for combinational propagation. No clock edge is applied because the
    # entity declares no clk port.
    await Timer(1, unit="ns")

    # The stimulus really uses identical nonzero operands.
    assert OPERAND_A == OPERAND_B and OPERAND_A != 0x00000000, (
        f"stimulus must use identical nonzero operands, "
        f"operand_a=0x{OPERAND_A:08X}, operand_b=0x{OPERAND_B:08X}"
    )

    # Output 1: result is the exact ADD result (modulo 2**32).
    expected_result = (OPERAND_A + OPERAND_B) & 0xFFFFFFFF
    observed_result = int(dut.result.value)
    assert observed_result == expected_result, (
        f"expected ADD result 0x{expected_result:08X} for "
        f"0x{OPERAND_A:08X} + 0x{OPERAND_B:08X}, "
        f"observed 0x{observed_result:08X}"
    )

    # Output 2: equal is '1' for identical bit patterns (the focal behavior).
    observed_equal = int(dut.equal.value)
    assert observed_equal == 1, (
        f"expected equal 1 for identical operands 0x{OPERAND_A:08X}, "
        f"observed {observed_equal}"
    )

    # Output 3: less_signed is '0' because equal operands are not less.
    observed_less_signed = int(dut.less_signed.value)
    assert observed_less_signed == 0, (
        f"expected less_signed 0 for equal operands 0x{OPERAND_A:08X}, "
        f"observed {observed_less_signed}"
    )

    # Output 4: less_unsigned is '0' because equal operands are not less.
    observed_less_unsigned = int(dut.less_unsigned.value)
    assert observed_less_unsigned == 0, (
        f"expected less_unsigned 0 for equal operands 0x{OPERAND_A:08X}, "
        f"observed {observed_less_unsigned}"
    )
