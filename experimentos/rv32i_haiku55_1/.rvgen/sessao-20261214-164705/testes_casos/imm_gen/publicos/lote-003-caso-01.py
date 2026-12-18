import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


MASK32 = 0xFFFFFFFF


def _sext(value, bits):
    """Sign-extend the low `bits` bits of value to a 32-bit unsigned integer."""
    value &= (1 << bits) - 1
    if value & (1 << (bits - 1)):
        value -= 1 << bits
    return value & MASK32


def _field(instr, hi, lo):
    """Return instr[hi:lo] as an unsigned integer."""
    return (instr >> lo) & ((1 << (hi - lo + 1)) - 1)


def _bit(instr, k):
    """Return instr[k] as 0 or 1."""
    return (instr >> k) & 1


def expected_immediates(instr):
    """Independent bit-position oracle built directly from the RV32I mapping.

    Returns (imm_i, imm_s, imm_b, imm_u, imm_j) as 32-bit unsigned integers.
    """
    imm_i = _sext(_field(instr, 31, 20), 12)

    s_raw = (_field(instr, 31, 25) << 5) | _field(instr, 11, 7)
    imm_s = _sext(s_raw, 12)

    b_raw = (
        (_bit(instr, 31) << 12)
        | (_bit(instr, 7) << 11)
        | (_field(instr, 30, 25) << 5)
        | (_field(instr, 11, 8) << 1)
    )
    imm_b = _sext(b_raw, 13)

    imm_u = instr & 0xFFFFF000

    j_raw = (
        (_bit(instr, 31) << 20)
        | (_field(instr, 19, 12) << 12)
        | (_bit(instr, 20) << 11)
        | (_field(instr, 30, 21) << 1)
    )
    imm_j = _sext(j_raw, 21)

    return imm_i, imm_s, imm_b, imm_u, imm_j


async def drive_and_read(dut, word):
    """Drive instr combinationally, settle, and read all five public outputs."""
    dut.instr.value = word & MASK32
    await Timer(1, unit="ns")
    return (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )


def check_all_against_oracle(observed, word, label):
    """Compare all five outputs against the oracle with explicit hex messages."""
    names = ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j")
    expected = expected_immediates(word)
    for name, got, exp in zip(names, observed, expected):
        assert got == exp, (
            f"{label}: instr=0x{word:08X} {name}: "
            f"expected 0x{exp:08X}, observed 0x{got:08X}"
        )


@cocotb.test()
async def test_imm_gen_u_sign_bit_routing_without_sign_extension(dut):
    """U-format sign bit: instr[31] reaches imm_u[31] only, low 12 bits forced zero.

    Support: a legal negative addi re-confirms imm_i sign fill through the port.
    New case: a legal lui whose 20-bit upper immediate is 0x80000 (only its MSB
    set). Expected imm_u = 0x80000000 with no fill into imm_u[30:12].
    """
    # Support path: legal negative I-type addi (re-confirms imm_i sign fill).
    support_program = assemble_rv32i("addi x1, x0, -2")
    support_word = support_program[min(support_program.keys())]
    support_observed = await drive_and_read(dut, support_word)
    check_all_against_oracle(support_observed, support_word, "support addi")
    support_imm_i = support_observed[0]
    assert support_imm_i == 0xFFFFFFFE, (
        f"support addi imm_i: expected 0xFFFFFFFE, observed 0x{support_imm_i:08X}"
    )

    # New case: legal lui with only the most significant upper-immediate bit set.
    # 524288 is 0x80000, i.e. imm[19] = 1 and all other upper-immediate bits 0.
    lui_program = assemble_rv32i("lui x5, 524288")
    lui_word = lui_program[min(lui_program.keys())]
    observed = await drive_and_read(dut, lui_word)
    check_all_against_oracle(observed, lui_word, "new lui case")

    imm_i, imm_s, imm_b, imm_u, imm_j = observed

    # Causal check: only bit 31 of imm_u is set, bits 30:0 are zero.
    assert imm_u == 0x80000000, (
        f"lui 0x80000 imm_u: expected 0x80000000, observed 0x{imm_u:08X}"
    )
    assert (imm_u & 0x00000FFF) == 0x000, (
        f"lui 0x80000 imm_u[11:0]: expected 0x000, observed 0x{imm_u & 0xFFF:03X}"
    )
    assert (imm_u & 0x7FFFFFFF) == 0x00000000, (
        f"lui 0x80000 imm_u[30:0]: expected 0x00000000, observed 0x{imm_u & 0x7FFFFFFF:08X}"
    )
