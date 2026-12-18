import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    """Smoke test: verify combinational ADD operation through public ports."""
    dut.op_a.value = 0x00000010
    dut.op_b.value = 0x00000003
    dut.alu_op.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = 0x00000013
    assert observed == expected, (
        f"ADD (alu_op=0x0, op_a=0x00000010, op_b=0x00000003): "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )
