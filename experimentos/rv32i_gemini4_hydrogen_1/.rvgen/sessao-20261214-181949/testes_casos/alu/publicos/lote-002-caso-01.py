import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_modular_wraparound(dut):
    """Verify 32-bit modular ADD and SUB wrap-around across signed and unsigned boundaries."""
    alu_add = 0x0
    alu_sub = 0x8
    mask32 = 0xFFFFFFFF

    test_groups = [
        (0x7FFFFFFF, (0x00000000, 0x00000001, 0xFFFFFFFF)),
        (0x00000000, (0x00000001, 0x80000000, 0xFFFFFFFF)),
    ]

    for a_val, b_values in test_groups:
        for b_val in b_values:
            for alu_op, op_name, expected in (
                (alu_add, "ADD", (a_val + b_val) & mask32),
                (alu_sub, "SUB", (a_val - b_val) & mask32),
            ):
                dut.a.value = a_val
                dut.b.value = b_val
                dut.alu_op.value = alu_op

                await Timer(1, unit="ns")

                observed = int(dut.result.value)
                assert observed == expected, (
                    f"{op_name} (alu_op=0x{alu_op:01X}) mismatch for "
                    f"a=0x{a_val:08X}, b=0x{b_val:08X}: "
                    f"expected 0x{expected:08X}, got 0x{observed:08X}"
                )
