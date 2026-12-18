import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_zero_instruction_all_immediates_zero(dut):
    """The zero instruction must produce zero on all five immediate outputs.

    immediate_generator is purely combinational: drive the single public
    input to the zero instruction word, let the logic settle, and check
    that imm_i, imm_s, imm_b, imm_u and imm_j are each exactly zero.
    """
    # Zero instruction word: every immediate field is zero, so every
    # immediate output must be zero as well.
    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")

    assert int(dut.imm_i.value) == 0x00000000, (
        "imm_i expected 0x00000000 for instr = 0x00000000, "
        f"got 0x{int(dut.imm_i.value):08X}"
    )
    assert int(dut.imm_s.value) == 0x00000000, (
        "imm_s expected 0x00000000 for instr = 0x00000000, "
        f"got 0x{int(dut.imm_s.value):08X}"
    )
    assert int(dut.imm_b.value) == 0x00000000, (
        "imm_b expected 0x00000000 for instr = 0x00000000, "
        f"got 0x{int(dut.imm_b.value):08X}"
    )
    assert int(dut.imm_u.value) == 0x00000000, (
        "imm_u expected 0x00000000 for instr = 0x00000000, "
        f"got 0x{int(dut.imm_u.value):08X}"
    )
    assert int(dut.imm_j.value) == 0x00000000, (
        "imm_j expected 0x00000000 for instr = 0x00000000, "
        f"got 0x{int(dut.imm_j.value):08X}"
    )
