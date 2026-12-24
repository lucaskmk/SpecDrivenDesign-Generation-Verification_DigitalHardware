import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_round_smoke(dut):
    """Exact normal value: sign, exponent and fraction are packed unchanged."""
    dut.sign.value = 0
    dut.exp.value = 133
    dut.sig.value = 0x491A2B0
    dut.rm.value = 0x0

    await Timer(1, unit="ns")

    expected = 0x42923456
    observed = int(dut.result.value)
    assert observed == expected, (
        f"result: expected 0x{expected:08X}, observed 0x{observed:08X} "
        "(sign=0, exp=133, sig=0x491A2B0, rm=0x0)"
    )
