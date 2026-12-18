import cocotb
from cocotb.triggers import Timer


def _expected_fsgnj_result(op: int, a: int, b: int) -> int:
    """Compute IEEE-754 binary32 FSGNJ.S/FSGNJN.S/FSGNJX.S bit pattern."""
    sa = (a >> 31) & 0x1
    sb = (b >> 31) & 0x1
    if op == 0x0:
        s_out = sb
    elif op == 0x1:
        s_out = sb ^ 0x1
    elif op == 0x2:
        s_out = sa ^ sb
    else:
        raise ValueError(f"Unsupported sign-injection op 0x{op:01X}")
    return (s_out << 31) | (a & 0x7FFFFFFF)


@cocotb.test()
async def test_fpu_conv_cmp_sign_injection_matrix(dut):
    """Verify FSGNJ.S/FSGNJN.S/FSGNJX.S across all 4 sign pairs and non-canonical payloads."""
    ops = (
        (0x0, "FSGNJ.S"),
        (0x1, "FSGNJN.S"),
        (0x2, "FSGNJX.S"),
    )

    payload_pairs = (
        ("normal", 0x3F800123, 0x40200456),
        ("subnormal", 0x00000123, 0x00400456),
        ("snan", 0x7F800123, 0x7FA00456),
        ("qnan", 0x7FC00123, 0x7FE00456),
    )

    sign_pairs = (
        (0x0, 0x0),
        (0x0, 0x1),
        (0x1, 0x0),
        (0x1, 0x1),
    )

    fixed_rm = 0x0

    for category, a_mag, b_mag in payload_pairs:
        assert a_mag != b_mag, (
            f"Test vector setup error in {category}: magnitudes must differ "
            f"(0x{a_mag:08X} vs 0x{b_mag:08X})"
        )
        for sa, sb in sign_pairs:
            a_val = (sa << 31) | a_mag
            b_val = (sb << 31) | b_mag
            for op_code, op_name in ops:
                dut.a.value = a_val
                dut.b.value = b_val
                dut.op.value = op_code
                dut.rm.value = fixed_rm

                await Timer(1, unit="ns")

                expected_result = _expected_fsgnj_result(op_code, a_val, b_val)
                observed_result = int(dut.result.value)
                observed_fflags = int(dut.fflags.value)

                assert observed_result == expected_result, (
                    f"{op_name} ({category}, sa=0x{sa:01X}, sb=0x{sb:01X}, "
                    f"a=0x{a_val:08X}, b=0x{b_val:08X}) result mismatch: "
                    f"expected 0x{expected_result:08X}, got 0x{observed_result:08X}"
                )
                assert observed_fflags == 0x00, (
                    f"{op_name} ({category}, a=0x{a_val:08X}, b=0x{b_val:08X}) "
                    f"fflags mismatch: expected 0x00, got 0x{observed_fflags:02X}"
                )
