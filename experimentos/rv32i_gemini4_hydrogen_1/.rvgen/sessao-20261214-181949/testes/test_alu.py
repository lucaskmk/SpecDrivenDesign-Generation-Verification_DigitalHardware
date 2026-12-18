import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_smoke(dut):
    """Minimal smoke test verifying combinational ADD on alu."""
    dut.a.value = 0x10000002
    dut.b.value = 0x00000003
    dut.alu_op.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = 0x10000005
    assert observed == expected, (
        f"ADD mismatch: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
