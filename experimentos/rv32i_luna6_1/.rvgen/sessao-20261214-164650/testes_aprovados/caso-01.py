import cocotb
from cocotb.triggers import Timer


def _encode_addi(rd, rs1, immediate):
    """Encode a legal RV32I ADDI instruction."""
    immediate &= 0xFFF
    return (
        (immediate << 20)
        | (rs1 << 15)
        | (rd << 7)
        | 0x13
    ) & 0xFFFFFFFF


def _sign_extend(value, width):
    sign_bit = 1 << (width - 1)
    return (value ^ sign_bit) - sign_bit


def _immediate_oracle(instr):
    imm_i = _sign_extend((instr >> 20) & 0xFFF, 12)

    imm_s_raw = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_s = _sign_extend(imm_s_raw, 12)

    imm_b_raw = (
        (((instr >> 31) & 0x1) << 12)
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1)
    )
    imm_b = _sign_extend(imm_b_raw, 13)

    imm_u = instr & 0xFFFFF000

    imm_j_raw = (
        (((instr >> 31) & 0x1) << 20)
        | (((instr >> 12) & 0xFF) << 12)
        | (((instr >> 20) & 0x1) << 11)
        | (((instr >> 21) & 0x3FF) << 1)
    )
    imm_j = _sign_extend(imm_j_raw, 21)

    return tuple(
        value & 0xFFFFFFFF for value in (imm_i, imm_s, imm_b, imm_u, imm_j)
    )


async def _drive_and_check(dut, instr, label):
    dut.instr.value = instr & 0xFFFFFFFF
    await Timer(1, unit="ns")

    observed = (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )
    expected = _immediate_oracle(instr)
    assert observed == expected, (
        f"{label}: expected {[f'0x{x:08X}' for x in expected]}, "
        f"observed {[f'0x{x:08X}' for x in observed]}"
    )
    return observed


@cocotb.test()
async def test_addi_immediate_instr20_routing(dut):
    baseline_instr = _encode_addi(rd=5, rs1=6, immediate=0)
    focal_instr = _encode_addi(rd=5, rs1=6, immediate=1)

    assert focal_instr ^ baseline_instr == 0x00100000, (
        "expected the legal ADDI pair to differ only at instr[20], "
        f"observed 0x{baseline_instr:08X} and 0x{focal_instr:08X}"
    )

    baseline = await _drive_and_check(dut, baseline_instr, "zero-immediate ADDI")
    focal = await _drive_and_check(dut, focal_instr, "one-immediate ADDI")

    observed_differences = tuple(a ^ b for a, b in zip(baseline, focal))
    expected_differences = (
        0x00000001,
        0x00000000,
        0x00000000,
        0x00100000,
        0x00000800,
    )
    assert observed_differences == expected_differences, (
        "instr[20] routing: expected differences "
        f"{[f'0x{x:08X}' for x in expected_differences]}, observed "
        f"{[f'0x{x:08X}' for x in observed_differences]}"
    )
