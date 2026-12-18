import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def reference_imm_j(word: int) -> int:
    """Independent reference model for the J-type immediate."""
    imm = 0
    # imm_j(0) = 0 (already zero)
    # imm_j(10:1) = instr(30:21)
    for i in range(10):
        imm |= ((word >> (21 + i)) & 1) << (1 + i)
    # imm_j(11) = instr(20)
    imm |= ((word >> 20) & 1) << 11
    # imm_j(19:12) = instr(19:12)
    for i in range(8):
        imm |= ((word >> (12 + i)) & 1) << (12 + i)
    # imm_j(20) = instr(31)
    imm |= ((word >> 31) & 1) << 20
    # imm_j(31:21) = instr(31) replicated
    sign = (word >> 31) & 1
    for i in range(21, 32):
        imm |= sign << i
    return imm


@cocotb.test()
async def test_imm_j_backward_jal(dut):
    """Combinational test: imm_j extracts the sign-extended J-type immediate."""
    # Assemble a legal RV32I program with a backward JAL.
    # The JAL at pc=4 jumps back to pc=0, giving a negative offset.
    program = assemble_rv32i(
        "back:\n"
        "addi x0, x0, 0\n"
        "jal x1, back\n"
    )
    # The JAL instruction is at pc=4.
    instr_word = program[4]

    # Sanity checks on the stimulus: it must be a JAL with a negative offset.
    opcode = instr_word & 0x7F
    assert opcode == 0x6F, (
        f"expected JAL opcode 0x6F, observed 0x{opcode:02X}"
    )
    assert (instr_word >> 31) & 1 == 1, (
        "expected negative JAL offset (instr(31) = 1), "
        f"observed instr = 0x{instr_word:08X}"
    )
    # The offset source fields must be non-zero as required by the plan.
    assert ((instr_word >> 21) & 0x3FF) != 0, (
        "expected non-zero instr(30:21), "
        f"observed instr = 0x{instr_word:08X}"
    )
    assert ((instr_word >> 20) & 1) != 0, (
        "expected non-zero instr(20), "
        f"observed instr = 0x{instr_word:08X}"
    )
    assert ((instr_word >> 12) & 0xFF) != 0, (
        "expected non-zero instr(19:12), "
        f"observed instr = 0x{instr_word:08X}"
    )

    # Drive the instruction word and wait for combinational settling.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    observed = int(dut.imm_j.value)
    expected = reference_imm_j(instr_word)

    assert observed == expected, (
        f"expected imm_j = 0x{expected:08X} for instr = 0x{instr_word:08X}, "
        f"observed 0x{observed:08X}"
    )

    # Explicit bit-level checks from the contract.
    assert (observed & 1) == 0, (
        f"expected imm_j(0) = 0, observed imm_j = 0x{observed:08X}"
    )
    assert ((observed >> 12) & 0xFF) == ((instr_word >> 12) & 0xFF), (
        f"expected imm_j(19:12) = 0x{(instr_word >> 12) & 0xFF:02X}, "
        f"observed 0x{(observed >> 12) & 0xFF:02X}"
    )
    assert ((observed >> 11) & 1) == ((instr_word >> 20) & 1), (
        f"expected imm_j(11) = {((instr_word >> 20) & 1)}, "
        f"observed {((observed >> 11) & 1)}"
    )
    assert ((observed >> 1) & 0x3FF) == ((instr_word >> 21) & 0x3FF), (
        f"expected imm_j(10:1) = 0x{((instr_word >> 21) & 0x3FF):03X}, "
        f"observed 0x{((observed >> 1) & 0x3FF):03X}"
    )
    sign = (instr_word >> 31) & 1
    assert ((observed >> 20) & 1) == sign, (
        f"expected imm_j(20) = {sign}, observed {((observed >> 20) & 1)}"
    )
    assert ((observed >> 21) & 0x7FF) == (0x7FF if sign else 0), (
        f"expected imm_j(31:21) = 0x{(0x7FF if sign else 0):03X}, "
        f"observed 0x{((observed >> 21) & 0x7FF):03X}"
    )
