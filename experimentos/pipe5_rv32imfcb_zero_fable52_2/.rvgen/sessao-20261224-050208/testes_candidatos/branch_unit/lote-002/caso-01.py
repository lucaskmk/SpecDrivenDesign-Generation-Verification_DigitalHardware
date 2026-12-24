import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

# Normative base vector (satisfies Rule A)
BASE_PC = 0x00001000
BASE_IMM = 0x00000124
BASE_RS1 = 0x00020007
BASE_RS2 = 0x00300000
FUNCT3_BEQ = 0x0


def add32(a, b):
    """32-bit modular addition reference."""
    return (a + b) & MASK32


@cocotb.test()
async def test_target_pc_relative_idle(dut):
    """target = (pc + imm) mod 2^32 on the non-JALR path with no class flag asserted."""
    # Drive every input to a known value: idle base vector, no control class asserted
    dut.pc.value = BASE_PC
    dut.imm.value = BASE_IMM
    dut.rs1_data.value = BASE_RS1
    dut.rs2_data.value = BASE_RS2
    dut.funct3.value = FUNCT3_BEQ
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.is_compressed.value = 0

    # Combinational settle time, no clock involved
    await Timer(1, unit="ns")

    # Reference model candidates
    expected = add32(BASE_PC, BASE_IMM)
    jalr_uncleared = add32(BASE_RS1, BASE_IMM)
    jalr_cleared = jalr_uncleared & 0xFFFFFFFE
    rs2_sum = add32(BASE_RS2, BASE_IMM)
    link_c = add32(BASE_PC, 2)
    link_u = add32(BASE_PC, 4)

    # Sanity of the stimulus itself (Rule A): the expected value must be
    # distinguishable from every wrong-source candidate.
    wrong = {
        "(rs1_data + imm) with bit 0 cleared": jalr_cleared,
        "rs1_data + imm (uncleared)": jalr_uncleared,
        "rs2_data + imm": rs2_sum,
        "pc + 2": link_c,
        "pc + 4": link_u,
    }
    for name, value in wrong.items():
        assert expected != value, (
            f"stimulus not discriminating: expected pc + imm 0x{expected:08X} "
            f"coincides with {name} 0x{value:08X}"
        )

    # All 32 bits of target must be resolved to 0 or 1
    target_value = dut.target.value
    assert target_value.is_resolvable, (
        f"target has unresolved bits: expected a fully resolved value "
        f"0x{expected:08X}, observed {target_value}"
    )
    observed = int(target_value)

    # Focal check: PC-relative modular sum, no bit forced or masked
    assert observed == expected, (
        f"target mismatch on non-JALR path: expected 0x{expected:08X} "
        f"(pc + imm), observed 0x{observed:08X}"
    )

    # Confirm the PC-relative source was selected, not any other candidate
    for name, value in wrong.items():
        assert observed != value, (
            f"target selected wrong source: expected 0x{expected:08X} (pc + imm), "
            f"observed 0x{observed:08X} which equals {name}"
        )
