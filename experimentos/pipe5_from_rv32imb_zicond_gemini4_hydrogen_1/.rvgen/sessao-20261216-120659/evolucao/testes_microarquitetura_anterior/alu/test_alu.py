import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    """Smoke test for combinational ADD operation on alu."""
    dut.a.value = 0x00000015
    dut.b.value = 0x00000027
    dut.alu_op.value = 0x00

    await Timer(1, unit="ns")

    expected = 0x0000003C
    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD mismatch: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
