import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _sext(value, width):
    sign_bit = 0x1 << (width - 1)
    mask = (0x1 << width) - 0x1
    value &= mask
    if value & sign_bit:
        return (value | (~mask & 0xFFFFFFFF)) & 0xFFFFFFFF
    return value


def _expected_imms(instr):
    imm_i_raw = (instr >> 20) & 0xFFF
    imm_s_raw = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_b_raw = (
        (((instr >> 31) & 0x1) << 12)
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1)
    )
    imm_u = instr & 0xFFFFF000
    imm_j_raw = (
        (((instr >> 31) & 0x1) << 20)
        | (((instr >> 12) & 0xFF) << 12)
        | (((instr >> 20) & 0x1) << 11)
        | (((instr >> 21) & 0x3FF) << 1)
    )
    return {
        "imm_i": _sext(imm_i_raw, 12),
        "imm_s": _sext(imm_s_raw, 12),
        "imm_b": _sext(imm_b_raw, 13),
        "imm_u": imm_u,
        "imm_j": _sext(imm_j_raw, 21),
    }


def _read_outputs(dut):
    return {
        "imm_i": int(dut.imm_i.value),
        "imm_s": int(dut.imm_s.value),
        "imm_b": int(dut.imm_b.value),
        "imm_u": int(dut.imm_u.value),
        "imm_j": int(dut.imm_j.value),
    }


@cocotb.test()
async def test_imm_gen_sign_bit_polarity_and_u_non_extension(dut):
    program = assemble_rv32imb_zicond(
        "ori x11, x13, 859\n"
        "ori x11, x13, -1189"
    )
    instr_pos = program[0x00000000]
    instr_neg = program[0x00000004]

    assert (instr_pos ^ instr_neg) == 0x80000000, (
        f"Stimulus pair must differ only in bit 31: "
        f"expected XOR 0x80000000, got 0x{(instr_pos ^ instr_neg):08X}"
    )
    assert (instr_pos >> 31) == 0x0 and (instr_neg >> 31) == 0x1, (
        f"Expected sign bit 0 then 1: got pos=0x{instr_pos:08X}, neg=0x{instr_neg:08X}"
    )

    dut.instr.value = instr_pos
    await Timer(1, unit="ns")
    obs_pos = _read_outputs(dut)
    exp_pos = _expected_imms(instr_pos)
    for name in ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j"):
        assert obs_pos[name] == exp_pos[name], (
            f"Positive polarity {name} mismatch for instr=0x{instr_pos:08X}: "
            f"expected 0x{exp_pos[name]:08X}, got 0x{obs_pos[name]:08X}"
        )

    dut.instr.value = instr_neg
    await Timer(1, unit="ns")
    obs_neg = _read_outputs(dut)
    exp_neg = _expected_imms(instr_neg)
    for name in ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j"):
        assert obs_neg[name] == exp_neg[name], (
            f"Negative polarity {name} mismatch for instr=0x{instr_neg:08X}: "
            f"expected 0x{exp_neg[name]:08X}, got 0x{obs_neg[name]:08X}"
        )

    # Verify sign-extension bit flips and lower-bit invariance across the pair
    sign_ext_specs = (
        ("imm_i", 11, 0x000007FF, 0x001FFFFF),
        ("imm_s", 11, 0x000007FF, 0x001FFFFF),
        ("imm_b", 12, 0x00000FFF, 0x000FFFFF),
        ("imm_j", 20, 0x000FFFFF, 0x00000FFF),
    )
    for name, shift, low_mask, upper_ones in sign_ext_specs:
        pos_upper = obs_pos[name] >> shift
        neg_upper = obs_neg[name] >> shift
        assert pos_upper == 0x00000000, (
            f"{name} upper sign-extension bits with sign=0: "
            f"expected 0x00000000, got 0x{pos_upper:08X}"
        )
        assert neg_upper == upper_ones, (
            f"{name} upper sign-extension bits with sign=1: "
            f"expected 0x{upper_ones:08X}, got 0x{neg_upper:08X}"
        )
        pos_low = obs_pos[name] & low_mask
        neg_low = obs_neg[name] & low_mask
        assert pos_low == neg_low, (
            f"{name} lower bits altered across sign flip: "
            f"expected 0x{pos_low:08X}, got 0x{neg_low:08X}"
        )

    # Verify imm_u flips only bit 31 and does not propagate sign bits into bits 30..0
    assert (obs_pos["imm_u"] ^ obs_neg["imm_u"]) == 0x80000000, (
        f"imm_u XOR across sign flip mismatch: "
        f"expected 0x80000000, got 0x{(obs_pos['imm_u'] ^ obs_neg['imm_u']):08X}"
    )
    assert (obs_pos["imm_u"] & 0x7FFFFFFF) == (obs_neg["imm_u"] & 0x7FFFFFFF), (
        f"imm_u bits 30..0 altered across sign flip: "
        f"expected 0x{(obs_pos['imm_u'] & 0x7FFFFFFF):08X}, "
        f"got 0x{(obs_neg['imm_u'] & 0x7FFFFFFF):08X}"
    )
