import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_smoke(dut):
    dut.instr.value = 0x00500093
    await Timer(1, unit="ns")
    observed = int(dut.imm_i.value)
    expected = 0x00000005
    assert observed == expected, f"imm_i mismatch: expected 0x{expected:08X}, got 0x{observed:08X}"
