import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_i_immediate_sign_extension_smoke(dut):
    """Smoke test: imm_i sign-extends instr[31:20] (combinational, no clock, no reset)."""
    # Drive the only input to a known value: instr = 0xFFF00000
    # instr[31:20] = 0xFFF (negative 12-bit I-immediate), so imm_i must be 0xFFFFFFFF.
    dut.instr.value = 0xFFF00000
    await Timer(1, unit="ns")

    observed = int(dut.imm_i.value)
    expected = 0xFFFFFFFF
    assert observed == expected, (
        f"imm_i for instr=0xFFF00000: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
