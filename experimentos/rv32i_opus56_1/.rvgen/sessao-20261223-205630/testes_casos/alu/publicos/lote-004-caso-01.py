import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_unsigned_wrap(dut):
    """ADD: the carry out of bit 31 is discarded (sum modulo 2^32)."""
    alu_op = 0x0

    async def apply_add_and_check(label, operand_a, operand_b, expected):
        dut.operand_a.value = operand_a
        dut.operand_b.value = operand_b
        await Timer(1, unit="ns")

        observed = int(dut.result.value)
        assert observed == expected, (
            f"{label} alu_op=0x{alu_op:X} operand_a=0x{operand_a:08X} "
            f"operand_b=0x{operand_b:08X}: expected 0x{expected:08X}, "
            f"observed 0x{observed:08X}"
        )

    # The ADD selector is driven once and held constant for the whole test.
    dut.alu_op.value = alu_op

    # Support only: a known nonzero sum makes the wrapped zero a visible change.
    await apply_add_and_check(
        "ADD non-wrapping support", 0x00001001, 0x00000002, 0x00001003
    )

    # Focal stimulus: the carry crosses every bit and leaves bit 31.
    await apply_add_and_check(
        "ADD unsigned wrap", 0xFFFFFFFF, 0x00000001, 0x00000000
    )
