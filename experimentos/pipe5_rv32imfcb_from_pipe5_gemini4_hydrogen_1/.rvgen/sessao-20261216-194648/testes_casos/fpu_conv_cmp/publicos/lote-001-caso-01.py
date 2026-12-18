import struct

import cocotb
from cocotb.triggers import Timer


def _f32_from_bits(bits: int) -> float:
    return struct.unpack("<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]


def _bits_from_f32(val: float) -> int:
    return struct.unpack("<I", struct.pack("<f", val))[0]


def _expected_for_nominal_rne(a: int, b: int, op: int) -> tuple[str, int, int]:
    """Reference model for fixed asymmetric normal operands under RNE (rm = 0x0)."""
    fa = _f32_from_bits(a)
    fb = _f32_from_f32(b) if False else _f32_from_bits(b)
    sign_a = (a >> 31) & 0x1
    sign_b = (b >> 31) & 0x1
    mag_a = a & 0x7FFFFFFF

    if op == 0x0:
        return ("FSGNJ.S", (sign_b << 31) | mag_a, 0x00)
    if op == 0x1:
        return ("FSGNJN.S", ((sign_b ^ 0x1) << 31) | mag_a, 0x00)
    if op == 0x2:
        return ("FSGNJX.S", ((sign_a ^ sign_b) << 31) | mag_a, 0x00)
    if op == 0x3:
        return ("FMIN.S", a if fa < fb else b, 0x00)
    if op == 0x4:
        return ("FMAX.S", a if fa > fb else b, 0x00)
    if op == 0x5:
        return ("FEQ.S", 0x00000001 if fa == fb else 0x00000000, 0x00)
    if op == 0x6:
        return ("FLT.S", 0x00000001 if fa < fb else 0x00000000, 0x00)
    if op == 0x7:
        return ("FLE.S", 0x00000001 if fa <= fb else 0x00000000, 0x00)
    if op == 0x8:
        rounded = round(fa)
        if rounded < -0x80000000:
            return ("FCVT.W.S", 0x80000000, 0x10)
        if rounded > 0x7FFFFFFF:
            return ("FCVT.W.S", 0x7FFFFFFF, 0x10)
        fflags = 0x01 if rounded != fa else 0x00
        return ("FCVT.W.S", rounded & 0xFFFFFFFF, fflags)
    if op == 0x9:
        rounded = round(fa)
        if rounded < 0:
            return ("FCVT.WU.S", 0x00000000, 0x10)
        if rounded > 0xFFFFFFFF:
            return ("FCVT.WU.S", 0xFFFFFFFF, 0x10)
        fflags = 0x01 if rounded != fa else 0x00
        return ("FCVT.WU.S", rounded & 0xFFFFFFFF, fflags)
    if op == 0xA:
        signed_a = a - 0x100000000 if (a & 0x80000000) else a
        res = _bits_from_f32(float(signed_a))
        fflags = 0x01 if _f32_from_bits(res) != signed_a else 0x00
        return ("FCVT.S.W", res, fflags)
    if op == 0xB:
        res = _bits_from_f32(float(a))
        fflags = 0x01 if _f32_from_bits(res) != a else 0x00
        return ("FCVT.S.WU", res, fflags)
    if op == 0xC:
        exp_a = (a >> 23) & 0xFF
        frac_a = a & 0x7FFFFF
        assert 0x01 <= exp_a <= 0xFE and frac_a != 0x000000
        mask = 0x00000002 if sign_a == 0x1 else 0x00000040
        return ("FCLASS.S", mask, 0x00)
    if op == 0xD:
        return ("FMV.X.W", a, 0x00)
    if op == 0xE:
        return ("FMV.W.X", a, 0x00)
    return ("RESERVED", 0x00000000, 0x00)


@cocotb.test()
async def test_fpu_conv_cmp_op_decode(dut):
    """Sweep all op encodings (0x0..0xF) with fixed asymmetric normal operands and RNE."""
    # Fixed asymmetric normal operands:
    # a = 0xC0AC0003 (-5.3750014..., negative normal, non-zero fraction, in signed int32 range)
    # b = 0x40180005 (+2.3750012..., positive normal, distinct magnitude and fraction)
    # rm = 0x0 (RNE)
    fixed_a = 0xC0AC0003
    fixed_b = 0x40180005
    fixed_rm = 0x0

    dut.a.value = fixed_a
    dut.b.value = fixed_b
    dut.rm.value = fixed_rm

    for op_code in range(0x10):
        dut.op.value = op_code
        await Timer(1, unit="ns")

        mnemonic, exp_result, exp_fflags = _expected_for_nominal_rne(
            fixed_a, fixed_b, op_code
        )
        obs_result = int(dut.result.value)
        obs_fflags = int(dut.fflags.value)

        assert obs_result == exp_result, (
            f"op=0x{op_code:X} ({mnemonic}) result mismatch for "
            f"a=0x{fixed_a:08X}, b=0x{fixed_b:08X}, rm=0x{fixed_rm:X}: "
            f"expected 0x{exp_result:08X}, got 0x{obs_result:08X}"
        )
        assert obs_fflags == exp_fflags, (
            f"op=0x{op_code:X} ({mnemonic}) fflags mismatch for "
            f"a=0x{fixed_a:08X}, b=0x{fixed_b:08X}, rm=0x{fixed_rm:X}: "
            f"expected 0x{exp_fflags:02X}, got 0x{obs_fflags:02X}"
        )
