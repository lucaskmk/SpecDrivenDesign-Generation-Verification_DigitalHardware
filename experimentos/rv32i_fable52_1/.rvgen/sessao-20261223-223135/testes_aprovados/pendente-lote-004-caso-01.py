import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

OP_SLL = 0x2
OP_SRL = 0x6
OP_SRA = 0x7

SHIFT_OPS = ((OP_SLL, "SLL"), (OP_SRL, "SRL"), (OP_SRA, "SRA"))

SETTLE_NS = 1


def to_signed32(value):
    """Two's-complement signed interpretation of a 32-bit value."""
    value &= MASK32
    return value - (1 << 32) if value & 0x80000000 else value


def shift_reference(op, a, b):
    """Contract reference model for the three shift selector codes."""
    sh = b & 31
    if op == OP_SLL:
        return (a << sh) & MASK32
    if op == OP_SRL:
        return (a & MASK32) >> sh
    if op == OP_SRA:
        return (to_signed32(a) >> sh) & MASK32
    raise ValueError(f"not a shift selector code: 0x{op:X}")


def is_fully_resolved(value):
    """True when every bit of the sampled vector is a plain 0 or 1."""
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


async def sample_shift(dut, name, op, a, b):
    """Drive a, b and alu_op, wait the settling time, return resolved result."""
    dut.a.value = a & MASK32
    dut.b.value = b & MASK32
    dut.alu_op.value = op
    await Timer(SETTLE_NS, unit="ns")

    value = dut.result.value
    assert is_fully_resolved(value), (
        f"{name} a=0x{a:08X} b=0x{b:08X} alu_op=0x{op:X}: "
        f"expected a fully resolved 32-bit result, observed {value}"
    )
    return int(value) & MASK32


async def check_shift(dut, name, op, a, b):
    """Sample one shift vector and compare it with the reference model."""
    expected = shift_reference(op, a, b)
    observed = await sample_shift(dut, name, op, a, b)
    assert observed == expected, (
        f"{name} a=0x{a:08X} b=0x{b:08X} (amount 0x{b & 31:02X}) "
        f"alu_op=0x{op:X}: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
    return observed


@cocotb.test()
async def test_alu_shift_amount_slicing(dut):
    """T3: SLL/SRL/SRA shift distance is exactly b(4 downto 0), 0 to 31."""

    # Known values on every input before the first read (no clock, no reset).
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.alu_op.value = OP_SLL
    await Timer(SETTLE_NS, unit="ns")

    a_ends_set = 0x80000001   # both end bits set, sign bit set
    a_ends_clear = 0x7FFFFFFE  # sign bit clear, both end bits clear
    a_nonsym = 0xA5C3F00F      # non-symmetric data operand

    # ---- Full sweep of the low five bits of b, for two data operands ----
    for a in (a_ends_set, a_ends_clear):
        sign_set = (a >> 31) & 0x1
        for op, name in SHIFT_OPS:
            for amount in range(32):
                observed = await check_shift(dut, name, op, a, amount)

                if amount == 0:
                    assert observed == a, (
                        f"{name} amount 0x00 a=0x{a:08X}: "
                        f"expected 0x{a:08X} (a unchanged), "
                        f"observed 0x{observed:08X}"
                    )
                if amount == 31:
                    if op == OP_SLL:
                        boundary = (a & 0x1) << 31
                    elif op == OP_SRL:
                        boundary = (a >> 31) & 0x1
                    else:
                        boundary = 0xFFFFFFFF if sign_set else 0x00000000
                    assert observed == boundary, (
                        f"{name} amount 0x1F a=0x{a:08X}: "
                        f"expected 0x{boundary:08X}, observed 0x{observed:08X}"
                    )

    # ---- Non-symmetric data operand at representative distances ----
    for op, name in SHIFT_OPS:
        for amount in (0, 1, 4, 15, 16, 31):
            observed = await check_shift(dut, name, op, a_nonsym, amount)
            if amount == 0:
                assert observed == a_nonsym, (
                    f"{name} amount 0x00 a=0x{a_nonsym:08X}: "
                    f"expected 0x{a_nonsym:08X}, observed 0x{observed:08X}"
                )

    # ---- Upper-bit independence at boundary distances 0, 1 and 31 ----
    upper_forms = (
        ("upper bits all clear", 0x00000000),
        ("upper bits all set", 0xFFFFFFE0),
        ("only bit 5 set", 0x00000020),
    )
    for a in (a_ends_set, a_nonsym):
        for op, name in SHIFT_OPS:
            for amount in (0, 1, 31):
                expected = shift_reference(op, a, amount)
                samples = []
                for form_name, upper in upper_forms:
                    b = upper | amount
                    observed = await check_shift(dut, name, op, a, b)
                    assert observed == expected, (
                        f"{name} a=0x{a:08X} b=0x{b:08X} ({form_name}, "
                        f"amount 0x{amount:02X}): expected 0x{expected:08X}, "
                        f"observed 0x{observed:08X}"
                    )
                    samples.append((form_name, b, observed))
                base_name, base_b, base_obs = samples[0]
                for form_name, b, observed in samples[1:]:
                    assert observed == base_obs, (
                        f"{name} a=0x{a:08X} amount 0x{amount:02X}: upper bits "
                        f"of b changed the result; expected 0x{base_obs:08X} "
                        f"(b=0x{base_b:08X}, {base_name}), observed "
                        f"0x{observed:08X} (b=0x{b:08X}, {form_name})"
                    )

    # ---- Per-bit sensitivity of the low five bits of b ----
    single_bit_amounts = (0x01, 0x02, 0x04, 0x08, 0x10)
    for op, name in SHIFT_OPS:
        refs = [shift_reference(op, a_ends_set, amt) for amt in single_bit_amounts]
        assert len(set(refs)) == len(refs), (
            f"{name} reference pre-assertion: expected pairwise distinct "
            f"single-bit-distance results, observed "
            f"{[f'0x{r:08X}' for r in refs]}"
        )
        for upper in (0x00000000, 0xFFFFFFE0):
            observed_list = []
            for amount in single_bit_amounts:
                b = upper | amount
                observed = await check_shift(dut, name, op, a_ends_set, b)
                observed_list.append(observed)
            assert len(set(observed_list)) == len(observed_list), (
                f"{name} a=0x{a_ends_set:08X} upper bits of b=0x{upper:08X}: "
                f"expected pairwise distinct results "
                f"{[f'0x{r:08X}' for r in refs]} for single-bit distances, "
                f"observed {[f'0x{o:08X}' for o in observed_list]}"
            )

    # ---- SRL versus SRA fill at the same small distance ----
    srl_neg = await check_shift(dut, "SRL", OP_SRL, 0x80000000, 0x00000004)
    sra_neg = await check_shift(dut, "SRA", OP_SRA, 0x80000000, 0x00000004)
    assert srl_neg == 0x08000000, (
        f"SRL a=0x80000000 amount 0x04: expected 0x08000000, "
        f"observed 0x{srl_neg:08X}"
    )
    assert sra_neg == 0xF8000000, (
        f"SRA a=0x80000000 amount 0x04: expected 0xF8000000, "
        f"observed 0x{sra_neg:08X}"
    )
    assert srl_neg != sra_neg, (
        f"a=0x80000000 amount 0x04: expected SRL and SRA to differ "
        f"(0x08000000 versus 0xF8000000), observed SRL=0x{srl_neg:08X} "
        f"SRA=0x{sra_neg:08X}"
    )

    srl_pos = await check_shift(dut, "SRL", OP_SRL, 0x40000000, 0x00000004)
    sra_pos = await check_shift(dut, "SRA", OP_SRA, 0x40000000, 0x00000004)
    assert srl_pos == 0x04000000, (
        f"SRL a=0x40000000 amount 0x04: expected 0x04000000, "
        f"observed 0x{srl_pos:08X}"
    )
    assert sra_pos == 0x04000000, (
        f"SRA a=0x40000000 amount 0x04: expected 0x04000000, "
        f"observed 0x{sra_pos:08X}"
    )
    assert srl_pos == sra_pos, (
        f"a=0x40000000 amount 0x04: expected SRL and SRA equal at "
        f"0x04000000, observed SRL=0x{srl_pos:08X} SRA=0x{sra_pos:08X}"
    )
