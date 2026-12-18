import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _rv32i_j_imm(word: int) -> int:
    """Independent RV32I J-type immediate from the scattered instr fields."""
    w = word & 0xFFFFFFFF
    imm = (
        (((w >> 31) & 0x1) << 20)    # imm_j(20) = instr(31)
        | (((w >> 12) & 0xFF) << 12) # imm_j(19:12) = instr(19:12)
        | (((w >> 20) & 0x1) << 11)  # imm_j(11) = instr(20)
        | (((w >> 21) & 0x3FF) << 1) # imm_j(10:1) = instr(30:21)
    )
    # imm_j(0) is forced to 0; imm_j(31:21) is sign extension of instr(31).
    if (w >> 31) & 0x1:
        imm |= 0xFFE00000
    return imm & 0xFFFFFFFF


@cocotb.test()
async def imm_gen_j_type_backward_jal(dut):
    # Legal RV32I source with a label; the JAL target is backward.
    program = assemble_rv32i(
        "back:\n"
        "addi x1, x0, 1\n"
        "jal x2, back\n"
    )

    # imm_gen has no PC port; take the assembled JAL word (last instruction).
    jal_pc = max(program, key=int)
    instr_word = int(program[jal_pc]) & 0xFFFFFFFF

    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    observed = int(dut.imm_j.value)
    expected = _rv32i_j_imm(instr_word)

    assert observed == expected, (
        f"imm_j expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
    assert (observed & 0x1) == 0, (
        f"imm_j LSB must be forced to 0, observed 0x{observed:08X}"
    )

    sign_bits = (observed >> 21) & 0x7FF
    expected_sign_bits = 0x7FF if ((instr_word >> 31) & 0x1) else 0x0
    assert sign_bits == expected_sign_bits, (
        f"imm_j sign-extension bits expected 0x{expected_sign_bits:03X}, "
        f"observed 0x{sign_bits:03X}"
    )
