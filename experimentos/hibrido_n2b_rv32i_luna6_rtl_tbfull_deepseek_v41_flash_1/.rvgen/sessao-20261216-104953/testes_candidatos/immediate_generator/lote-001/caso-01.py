import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_zero_instruction_all_immediates_zero(dut):
    """Drive instr = 0x00000000 and check all five immediate outputs are zero."""
    # All-zero instruction word: no instruction bit is set to one.
    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")

    imm_i = int(dut.imm_i.value)
    imm_s = int(dut.imm_s.value)
    imm_b = int(dut.imm_b.value)
    imm_u = int(dut.imm_u.value)
    imm_j = int(dut.imm_j.value)

    assert imm_i == 0x00000000, (
        f"imm_i expected 0x00000000, observed 0x{imm_i:08X}"
    )
    assert imm_s == 0x00000000, (
        f"imm_s expected 0x00000000, observed 0x{imm_s:08X}"
    )
    assert imm_b == 0x00000000, (
        f"imm_b expected 0x00000000, observed 0x{imm_b:08X}"
    )
    assert imm_u == 0x00000000, (
        f"imm_u expected 0x00000000, observed 0x{imm_u:08X}"
    )
    assert imm_j == 0x00000000, (
        f"imm_j expected 0x00000000, observed 0x{imm_j:08X}"
    )
