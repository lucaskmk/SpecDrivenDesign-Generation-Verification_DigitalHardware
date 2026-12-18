import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def expected_imm_b(word):
    """Compute the B-type immediate from the RV32I instruction word.

    The B-type immediate is sign-extended from instr(31) and has bit 0
    forced to zero.  Bit routing follows the RV32I specification:
        imm_b(4:1)   = instr(11:8)
        imm_b(10:5)  = instr(30:25)
        imm_b(11)    = instr(7)
        imm_b(12)    = instr(31)
        imm_b(31:13) = instr(31) (sign extension)
    """
    imm = 0
    imm |= ((word >> 8) & 0xF) << 1      # imm_b(4:1) = instr(11:8)
    imm |= ((word >> 25) & 0x3F) << 5    # imm_b(10:5) = instr(30:25)
    imm |= ((word >> 7) & 1) << 11       # imm_b(11) = instr(7)
    imm |= ((word >> 31) & 1) << 12      # imm_b(12) = instr(31)
    # imm_b(0) is constant 0 (already zero)
    # Sign-extend from bit 12
    if imm & 0x1000:
        imm -= 0x2000
    return imm & 0xFFFFFFFF


@cocotb.test()
async def test_imm_b_branch_negative_offset(dut):
    """Combinational test: imm_b extracts the B-type immediate from a legal
    RV32I conditional branch with a negative offset.

    A branch with a negative offset sets instr(31) and places non-zero bits
    in instr(11:8), instr(7), and instr(30:25), exercising the B-type field
    routing and sign extension.
    """
    # Assemble a legal RV32I program: a conditional branch with a negative
    # offset.  The branch is the second instruction (address 4) and targets
    # the first instruction (address 0), giving offset -4.
    program = assemble_rv32i(
        "target:\n"
        "addi x1, x0, 0\n"
        "beq x1, x1, target\n"
    )
    # Fetch the branch instruction word from address 4.
    branch_word = program[4]

    # Drive the instruction word into the DUT.
    dut.instr.value = branch_word
    await Timer(1, unit="ns")

    # Sample the B-type immediate output.
    observed = int(dut.imm_b.value)
    expected = expected_imm_b(branch_word)

    assert observed == expected, (
        f"expected imm_b = 0x{expected:08X} for instr = 0x{branch_word:08X}, "
        f"observed 0x{observed:08X}"
    )

    # Explicit check that bit 0 is forced to zero.
    assert (observed & 1) == 0, (
        f"expected imm_b(0) = 0, observed imm_b = 0x{observed:08X}"
    )

    # Explicit check that bits 31:13 replicate instr(31) (sign extension).
    sign_bit = (branch_word >> 31) & 1
    sign_extension = (observed >> 13) & 0x7FFFF  # bits 31:13 (19 bits)
    expected_sign_extension = 0x7FFFF if sign_bit else 0
    assert sign_extension == expected_sign_extension, (
        f"expected imm_b(31:13) = 0x{expected_sign_extension:05X} "
        f"(sign bit = {sign_bit}), observed 0x{sign_extension:05X}"
    )
