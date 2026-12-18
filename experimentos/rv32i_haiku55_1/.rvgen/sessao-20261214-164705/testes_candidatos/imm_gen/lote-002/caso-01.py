import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


MASK32 = 0xFFFFFFFF


def _sext(value, width):
    """Sign-extend an unsigned `width`-bit value to 32 bits (returned unsigned)."""
    value &= (1 << width) - 1
    if value >> (width - 1):
        value -= 1 << width
    return value & MASK32


def expected_imms(instr):
    """Independent bit-position oracle for the five immediates of imm_gen."""
    instr &= MASK32

    def b(k):
        return (instr >> k) & 1

    # I: instr[31:20] sign-extended from bit 11
    imm_i = _sext((instr >> 20) & 0xFFF, 12)

    # S: instr[31:25] -> imm[11:5], instr[11:7] -> imm[4:0]
    s_val = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_s = _sext(s_val, 12)

    # B: imm[12]=instr[31], imm[11]=instr[7], imm[10:5]=instr[30:25],
    #    imm[4:1]=instr[11:8], imm[0]=0
    b_val = ((b(31) << 12) | (b(7) << 11)
             | (((instr >> 25) & 0x3F) << 5)
             | (((instr >> 8) & 0xF) << 1))
    imm_b = _sext(b_val, 13)

    # U: instr[31:12], low 12 bits zero
    imm_u = instr & 0xFFFFF000

    # J: imm[20]=instr[31], imm[19:12]=instr[19:12], imm[11]=instr[20],
    #    imm[10:1]=instr[30:21], imm[0]=0
    j_val = ((b(31) << 20) | (((instr >> 12) & 0xFF) << 12)
             | (b(20) << 11) | (((instr >> 21) & 0x3FF) << 1))
    imm_j = _sext(j_val, 21)

    return {
        "imm_i": imm_i,
        "imm_s": imm_s,
        "imm_b": imm_b,
        "imm_u": imm_u,
        "imm_j": imm_j,
    }


def read_outputs(dut):
    return {
        "imm_i": int(dut.imm_i.value),
        "imm_s": int(dut.imm_s.value),
        "imm_b": int(dut.imm_b.value),
        "imm_u": int(dut.imm_u.value),
        "imm_j": int(dut.imm_j.value),
    }


async def drive_and_check(dut, instr, label):
    """Drive instr, settle combinationally, and compare all five outputs to the oracle."""
    instr &= MASK32
    dut.instr.value = instr
    await Timer(1, unit="ns")
    observed = read_outputs(dut)
    expected = expected_imms(instr)
    for name in ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j"):
        assert observed[name] == expected[name], (
            f"{label}: instr=0x{instr:08X} {name}: "
            f"expected 0x{expected[name]:08X}, observed 0x{observed[name]:08X}"
        )


def fetch_word(program, pc=0):
    """Fetch the instruction word at the given PC from an assemble_rv32i result."""
    return program[pc] & MASK32


@cocotb.test()
async def test_imm_gen_i_immediate_positive_max_zero_extension(dut):
    """New case: instr[31]=0 with all twelve I-field bits set zero-extends imm_i (no sign fill)."""
    # Support (smoke witness, not counted as new coverage): an all-ones I-field
    # with instr[31]=1 must read as all ones on imm_i through the public port.
    neg_program = assemble_rv32i("addi x1, x0, -1\njal x0, 4\n")
    neg_word = fetch_word(neg_program)
    assert (neg_word >> 31) & 1 == 1, "support word must have instr[31]=1"
    assert (neg_word >> 20) & 0xFFF == 0xFFF, "support word must have all-ones I-field"
    dut.instr.value = neg_word
    await Timer(1, unit="ns")
    observed = int(dut.imm_i.value)
    assert observed == 0xFFFFFFFF, (
        f"support smoke: imm_i expected 0xFFFFFFFF, observed 0x{observed:08X}"
    )

    # Support (approved single-bit witness, not counted as new coverage): one
    # I-field bit (instr[20]) with instr[31] clear routes to imm_i bit 0.
    single_program = assemble_rv32i("addi x1, x0, 1\njal x0, 4\n")
    single_word = fetch_word(single_program)
    await drive_and_check(dut, single_word, "support single-bit witness")

    # New case: legal OP-IMM addi whose 12-bit immediate is the largest positive
    # value (all payload bits set, sign bit clear). Only instr[31] differs from
    # the negative-immediate support word's payload pattern.
    program = assemble_rv32i("addi x5, x0, 2047\njal x0, 4\n")
    word = fetch_word(program)

    assert (word >> 31) & 1 == 0, "new-case word must have instr[31]=0"
    assert (word >> 20) & 0xFFF == 0x7FF, "new-case word must have all twelve I-field bits set"

    dut.instr.value = word
    await Timer(1, unit="ns")
    observed_i = int(dut.imm_i.value)
    expected_i = 0x000007FF
    assert observed_i == expected_i, (
        f"imm_i for instr=0x{word:08X}: expected 0x{expected_i:08X} "
        f"(12-bit payload zero-extended, no sign copies above bit 11), "
        f"observed 0x{observed_i:08X}"
    )

    # Remaining outputs must match the independent oracle for the same word.
    await drive_and_check(dut, word, "new case positive I-max")
