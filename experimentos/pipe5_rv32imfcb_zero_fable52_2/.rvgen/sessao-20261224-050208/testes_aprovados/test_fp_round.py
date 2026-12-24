import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_round_exact_one(dut):
    """Smoke test: exact +1.0 (exp=127, sig=0x4000000, RNE) packs to 0x3F800000 with no flags."""
    # Drive every input to a known value (entity is purely combinational: no clk, no rst).
    dut.sign.value = 0
    dut.exp.value = 127
    dut.sig.value = 0x4000000
    dut.rm.value = 0x0

    await Timer(1, unit="ns")

    observed = (int(dut.result.value), int(dut.flags.value))
    expected = (0x3F800000, 0x00)

    assert observed == expected, (
        "fp_round(sign=0, exp=127, sig=0x4000000, rm=0x0): "
        "expected result=0x%08X flags=0x%02X, observed result=0x%08X flags=0x%02X"
        % (expected[0], expected[1], observed[0], observed[1])
    )
