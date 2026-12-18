import struct
import cocotb
from cocotb.triggers import Timer


_NON_ROUNDING_OPS = (
    (0x0, "FSGNJ.S"),
    (0x1, "FSGNJN.S"),
    (0x2, "FSGNJX.S"),
    (0x3, "FMIN.S"),
    (0x4, "FMAX.S"),
    (0x5, "FEQ.S"),
    (0x6, "FLT.S"),
    (0x7, "FLE.S"),
    (0xC, "FCLASS.S"),
    (0xD, "FMV.X.W"),
    (0xE, "FMV.W.X"),
)


def _bits_to_f32(bits: int) -> float:
    return struct.unpack(">f", bits.to_bytes(4, "big"))[0]


def _expected_non_rounding_normal(op: int, a: int, b: int) -> tuple[int, int]:
    fa = _bits_to_f32(a)
    fb = _bits_to_f32(b)

    if op == 0x0:
        return ((b & 0x80000000) | (a & 0x7FFFFFFF), 0x0)
    if op == 0x1:
        return (((b ^ 0x80000000) & 0x80000000) | (a & 0x7FFFFFFF), 0x0)
    if op == 0x2:
        return (((a ^ b) & 0x80000000) | (a & 0x7FFFFFFF), 0x0)
    if op == 0x3:
        return (a if fa < fb else b, 0x0)
    if op == 0x4:
        return (a if fa > fb else b, 0x0)
    if op == 0x5:
        return (0x00000001 if fa == fb else 0x00000000, 0x0)
    if op == 0x6:
        return (0x00000001 if fa < fb else 0x00000000, 0x0)
    if op == 0x7:
        return (0x00000001 if fa <= fb else 0x00000000, 0x0)
    if op == 0xC:
        return (0x00000002 if (a & 0x80000000) != 0 else 0x00000040, 0x0)
    if op in (0xD, 0xE):
        return (a, 0x0)
    raise ValueError(f"Unsupported non-rounding op: 0x{op:X}")


@cocotb.test()
async def test_fpu_conv_cmp_non_rounding_rm_invariance(dut):
    """Verify all non-rounding operations ignore rm across all valid and reserved modes."""
    a = 0xC0500000  # -3.25 (negative normal)
    b = 0x40B80000  # +5.75 (positive normal)

    for op, mnemonic in _NON_ROUNDING_OPS:
        expected_result, expected_fflags = _expected_non_rounding_normal(op, a, b)

        for rm in range(8):
            dut.a.value = a
            dut.b.value = b
            dut.op.value = op
            dut.rm.value = rm

            await Timer(1, unit="ns")

            observed_result = int(dut.result.value)
            observed_fflags = int(dut.fflags.value)

            assert observed_result == expected_result, (
                f"{mnemonic} (op=0x{op:X}, rm=0x{rm:X}) result mismatch: "
                f"expected 0x{expected_result:08X}, got 0x{observed_result:08X}"
            )
            assert observed_fflags == expected_fflags, (
                f"{mnemonic} (op=0x{op:X}, rm=0x{rm:X}) fflags mismatch: "
                f"expected 0x{expected_fflags:02X}, got 0x{observed_fflags:02X}"
            )
