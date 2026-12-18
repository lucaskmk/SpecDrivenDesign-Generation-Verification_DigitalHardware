import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fpu_conv_cmp_smoke(dut):
    """Smoke test for fpu_conv_cmp executing FSGNJN.S."""
    dut.a.value = 0x3F800000
    dut.b.value = 0x40000000
    dut.op.value = 0x1
    dut.rm.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0xBF800000, (
        f"FSGNJN.S result mismatch: expected 0xBF800000, got 0x{observed:08X}"
    )
