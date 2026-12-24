import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_int_alu_zero_source_counts_return_32(dut):
    """CLZ and CTZ both return 32 when op_a contains no set bit."""
    op_a = 0x00000000
    op_b = 0xA5A5A5A5  # Constant non-zero value, ignored by unary operations
    expected = 0x00000020

    selections = (
        ("CLZ", 0x18),
        ("CTZ", 0x19),
    )

    for name, alu_op in selections:
        dut.alu_op.value = alu_op
        dut.op_a.value = op_a
        dut.op_b.value = op_b

        await Timer(1, unit="ns")

        observed_bits = str(dut.result.value)
        assert len(observed_bits) == 32 and set(observed_bits) <= {"0", "1"}, (
            f"{name} op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
            f"expected 0x{expected:08X} with only 0/1 values, "
            f"observed unresolved result {observed_bits}"
        )

        observed = int(dut.result.value)
        assert observed == expected, (
            f"{name} op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
            f"expected 0x{expected:08X}, observed 0x{observed:08X}"
        )
