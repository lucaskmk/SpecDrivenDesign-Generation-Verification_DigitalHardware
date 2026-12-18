import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_equal_output(dut):
    """Verify the equal output is '1' exactly when operand_a equals operand_b.

    Focal behavior: equality comparison output computed independently of
    the operation code.  The test drives equal operands to witness equal='1',
    then unequal operands to witness equal='0', completing the 'exactly when'
    contract without touching less_signed or less_unsigned.
    """

    # ---- Case 1: equal operands -> equal must be '1' ----
    # Drive all three input ports to known values before the first read.
    dut.operand_a.value = 0x00000005
    dut.operand_b.value = 0x00000005
    dut.operation.value = 0x0  # "0000" = add (fixed operation code)
    await Timer(1, unit="ns")

    observed = int(dut.equal.value)
    expected = 1
    assert observed == expected, (
        f"expected equal={expected} for equal operands "
        f"(0x00000005 == 0x00000005), observed {observed}"
    )

    # ---- Case 2: unequal operands -> equal must be '0' ----
    dut.operand_a.value = 0x00000005
    dut.operand_b.value = 0x00000006
    dut.operation.value = 0x0
    await Timer(1, unit="ns")

    observed = int(dut.equal.value)
    expected = 0
    assert observed == expected, (
        f"expected equal={expected} for unequal operands "
        f"(0x00000005 != 0x00000006), observed {observed}"
    )
