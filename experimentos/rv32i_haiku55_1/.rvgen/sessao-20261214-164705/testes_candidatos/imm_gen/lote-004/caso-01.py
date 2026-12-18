import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


MASK32 = 0xFFFFFFFF


def _sext(value, width):
    """Sign-extend a width-bit field to 32 bits."""
    value &= (1 << width) - 1
    if value & (1 << (width - 1)):
        value -= 1 << width
    return value & MASK32


def expected_imm(word):
    """Independent bit-position oracle from the imm_gen Behavior section.

    Returns (imm_i, imm_s, imm_b, imm_u, imm_j) as 32-bit unsigned ints.
    """
    word &= MASK32
    bit31 = (word >> 31) & 1
    bit20 = (word >> 20) & 1
    bit7 = (word >> 7) & 1

    # I: instr[31:20], sign-extended from bit 11.
    imm_i = _sext((word >> 20) & 0xFFF, 12)

    # S: instr[31:25] at imm[11:5], instr[11:7] at imm[4:0].
    s_field = (((word >> 25) & 0x7F) << 5) | ((word >> 7) & 0x1F)
    imm_s = _sext(s_field, 12)

    # B: imm[12]=instr[31], imm[11]=instr[7], imm[10:5]=instr[30:25],
    #    imm[4:1]=instr[11:8], imm[0]=0.
    b_field = (
        (bit31 << 12)
        | (bit7 << 11)
        | (((word >> 25) & 0x3F) << 5)
        | (((word >> 8) & 0xF) << 1)
    )
    imm_b = _sext(b_field, 13)

    # U: instr[31:12] at bits 31:12, zeros below.
    imm_u = word & 0xFFFFF000

    # J: imm[20]=instr[31], imm[19:12]=instr[19:12], imm[11]=instr[20],
    #    imm[10:1]=instr[30:21], imm[0]=0.
    j_field = (
        (bit31 << 20)
        | (((word >> 12) & 0xFF) << 12)
        | (bit20 << 11)
        | (((word >> 21) & 0x3FF) << 1)
    )
    imm_j = _sext(j_field, 21)

    return imm_i, imm_s, imm_b, imm_u, imm_j


def _read_outputs(dut):
    return (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )


async def _drive_and_read(dut, word):
    """Drive instr combinationally, wait a short delay, return all five outputs."""
    dut.instr.value = word & MASK32
    await Timer(1, unit="ns")
    return _read_outputs(dut)


async def _check_all_outputs(dut, word, label):
    observed = await _drive_and_read(dut, word)
    exp = expected_imm(word)
    names = ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j")
    for name, obs, ex in zip(names, observed, exp):
        assert obs == ex, (
            f"{label}: instr=0x{word & MASK32:08X} {name}: "
            f"expected 0x{ex:08X}, observed 0x{obs:08X}"
        )
    return observed


@cocotb.test()
async def test_imm_gen_s_low_field_bit7_to_imm_s_bit0(dut):
    """Focal: instr[7] alone (sb offset 1, sign bit clear) routes to imm_s[0]."""

    # Support 1: positive I-field zero extension (approved lote-002-caso-01 path).
    support_pos = assemble_rv32i("addi x1, x0, 2047")[0]
    await _check_all_outputs(dut, support_pos, "support positive I zero-extension")

    # Support 2: single-bit I-field routing instr[20] -> imm_i[0] (approved lote-001-caso-01 path).
    support_bit = assemble_rv32i("lb x1, 1(x0)")[0]
    obs_support = await _check_all_outputs(dut, support_bit, "support single-bit instr[20]")
    assert (obs_support[0] & 1) == 1, (
        f"support instr[20]: expected imm_i bit 0 set, observed imm_i=0x{obs_support[0]:08X}"
    )

    # Focal case: legal byte store with offset 1.
    # Only S-field bit set is instr[7] (imm[0]); instr[31] is clear.
    store_word = assemble_rv32i("sb x2, 1(x1)")[0]
    assert (store_word >> 31) & 1 == 0, (
        f"focal sb word: instr[31] must be clear, observed instr=0x{store_word:08X}"
    )

    observed = await _drive_and_read(dut, store_word)
    imm_s_obs = observed[1]
    expected_focal = 0x00000001
    assert imm_s_obs == expected_focal, (
        f"focal imm_s for instr=0x{store_word:08X}: "
        f"expected 0x{expected_focal:08X}, observed 0x{imm_s_obs:08X}"
    )

    # Cross-check: all five outputs against the oracle for the same word.
    await _check_all_outputs(dut, store_word, "focal cross-check")
