import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_int_alu_add_smoke(dut):
    """Smoke test: ADD produces the modular sum of op_a and op_b."""
    alu_op = 0x00  # ADD
    op_a = 0x12345678
    op_b = 0x11111111
    expected = 0x23456789

    dut.alu_op.value = alu_op
    dut.op_a.value = op_a
    dut.op_b.value = op_b

    await Timer(1, unit="ns")

    observed = dut.result.value
    assert observed == expected, (
        f"ADD op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
        f"expected 0x{expected:08X}, observed {observed}"
    )
