import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_immediate_generator_smoke(dut):
    # Drive the only input to a known value with instr(31) = 1 so the
    # sign-extension regions are exercised.
    instr_val = 0x89ABCDEF
    dut.instr.value = instr_val
    await Timer(1, unit="ns")

    # Independent reference calculation from the contract bit equations.
    i = instr_val
    sign = (i >> 31) & 1
    sext = 0xFFFFFFFF if sign else 0x00000000

    imm_i = ((i >> 20) & 0xFFF) | (sext & 0xFFFFF000)
    imm_s = ((i >> 7) & 0x1F) | (((i >> 25) & 0x7F) << 5) | (sext & 0xFFFFF800)
    imm_b = (((i >> 8) & 0xF) << 1) | (((i >> 25) & 0x3F) << 5) | \
            (((i >> 7) & 1) << 11) | (((i >> 31) & 1) << 12) | (sext & 0xFFFFE000)
    imm_u = i & 0xFFFFF000
    imm_j = (((i >> 21) & 0x3FF) << 1) | (((i >> 20) & 1) << 11) | \
            (i & 0x000FF000) | (((i >> 31) & 1) << 20) | (sext & 0xFFE00000)

    # cocotb 2: LogicArray has no .int attribute; use int(<LogicArray>).
    obs_i = int(dut.imm_i.value)
    obs_s = int(dut.imm_s.value)
    obs_b = int(dut.imm_b.value)
    obs_u = int(dut.imm_u.value)
    obs_j = int(dut.imm_j.value)

    assert (
        obs_i == imm_i and
        obs_s == imm_s and
        obs_b == imm_b and
        obs_u == imm_u and
        obs_j == imm_j
    ), (
        f"expected imm_i=0x{imm_i:08X} imm_s=0x{imm_s:08X} imm_b=0x{imm_b:08X} "
        f"imm_u=0x{imm_u:08X} imm_j=0x{imm_j:08X}, observed "
        f"imm_i=0x{obs_i:08X} imm_s=0x{obs_s:08X} "
        f"imm_b=0x{obs_b:08X} imm_u=0x{obs_u:08X} imm_j=0x{obs_j:08X}"
    )
