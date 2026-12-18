import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_smoke(dut):
    """Smoke test verifying I-type sign-extended immediate extraction."""
    dut.instr.value = 0x80100013
    await Timer(1, unit="ns")

    expected = 0xFFFFF801
    observed = int(dut.imm_i.value)
    assert observed == expected, (
        f"Expected imm_i=0x{expected:08X} for instr=0x80100013, "
        f"got 0x{observed:08X}"
    )
