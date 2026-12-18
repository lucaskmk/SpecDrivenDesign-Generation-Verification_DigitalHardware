import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_wraparound(dut):
    """ADD whose mathematical sum exceeds the 32-bit range returns the low 32 bits."""
    # Select ADD (operation encoding "0000") and hold it fixed for the whole test.
    dut.operation.value = 0x0

    # Each pair sums to a value that carries out of the 32-bit result range.
    cases = [
        (0xFFFFFFFF, 0x00000001),  # sum = 0x1_00000000
        (0xFFFFFFFF, 0xFFFFFFFF),  # sum = 0x1_FFFFFFFE
        (0x80000000, 0x80000000),  # sum = 0x1_00000000
        (0xFFFFFFFE, 0x00000003),  # sum = 0x1_00000001
    ]

    for operand_a, operand_b in cases:
        dut.operand_a.value = operand_a
        dut.operand_b.value = operand_b
        await Timer(1, unit="ns")

        expected = (operand_a + operand_b) & 0xFFFFFFFF
        observed = int(dut.result.value)
        assert observed == expected, (
            f"ADD wraparound expected result 0x{expected:08X}, "
            f"observed 0x{observed:08X} for "
            f"operand_a=0x{operand_a:08X}, operand_b=0x{operand_b:08X}"
        )
