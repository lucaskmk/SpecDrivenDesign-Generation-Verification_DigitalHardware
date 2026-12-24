import math
from fractions import Fraction

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


# Rounding-mode and selector codes
RM_RNE = 0x0
RM_RTZ = 0x1
SEL_DIV = 0
SEL_SQRT = 1

# Focal operands: 1.0 / 3.0
A_FOCAL = 0x3F800000
B_FOCAL = 0x40400000

# Decoy operands: 6.0 / 3.0 = 2.0 exactly
A_DECOY = 0x40C00000
B_DECOY = 0x40400000

# Normative reference vector for 1.0 / 3.0 under RNE
REF_RESULT = 0x3EAAAAAB
REF_FLAGS = 0x01

TIMEOUT_EDGES = 40
N_MIN = 24
N_MAX = 34
LEGAL_FLAGS = (0x00, 0x01, 0x03, 0x05, 0x08, 0x10)


def normal_to_fraction(bits):
    """Exact rational magnitude of a positive normal binary32 pattern."""
    e = (bits >> 23) & 0xFF
    f = bits & 0x7FFFFF
    assert 1 <= e <= 254 and (bits >> 31) == 0, "helper expects a positive normal"
    return Fraction(2 ** 23 + f) * Fraction(2) ** (e - 150)


def div_oracle(a_bits, b_bits):
    """Exact a/b for positive normals with a normal-range quotient.

    Returns (rne_bits, truncated_bits, inexact).
    """
    q = normal_to_fraction(a_bits) / normal_to_fraction(b_bits)
    exp = 0
    while Fraction(2) ** (exp + 1) <= q:
        exp += 1
    while Fraction(2) ** exp > q:
        exp -= 1
    scaled = q / (Fraction(2) ** (exp - 23))  # in [2^23, 2^24)
    sig = scaled.numerator // scaled.denominator
    rem = scaled - sig
    inexact = rem != 0

    def pack(s, e):
        if s == 2 ** 24:
            s >>= 1
            e += 1
        biased = e + 127
        assert 1 <= biased <= 254, "oracle helper only covers normal results"
        return (biased << 23) | (s - 2 ** 23)

    trunc_bits = pack(sig, exp)
    half = Fraction(1, 2)
    if rem > half or (rem == half and (sig & 1) == 1):
        rne_bits = pack(sig + 1, exp)
    else:
        rne_bits = pack(sig, exp)
    return rne_bits, trunc_bits, inexact


def sqrt_six_candidates():
    """sqrt(6.0) as binary32, nearest and truncated (decoy selector values)."""
    n = 6 << 44
    s = math.isqrt(n)  # in [2^23, 2^24), value = s * 2^-22
    rem = n - s * s
    trunc_bits = (128 << 23) | (s - 2 ** 23)
    s_near = s + 1 if rem > s else s
    near_bits = (128 << 23) | (s_near - 2 ** 23)
    return near_bits, trunc_bits


@cocotb.test()
async def test_fpu_divsqrt_div_inexact_rne_nx(dut):
    """FDIV.S 1.0 / 3.0 under RNE: rounded quotient, NX only, numeric latency."""
    # Independent oracle, cross-checked with the normative vector.
    exp_result, trunc_result, inexact = div_oracle(A_FOCAL, B_FOCAL)
    assert inexact, "oracle: 1.0 / 3.0 is expected to be inexact"
    assert exp_result == REF_RESULT, (
        f"oracle expected 0x{REF_RESULT:08X}, computed 0x{exp_result:08X}"
    )
    assert exp_result == trunc_result + 1, (
        f"oracle: expected round-up of 0x{trunc_result:08X}, got 0x{exp_result:08X}"
    )
    exp_flags = REF_FLAGS

    decoy_quot, decoy_trunc, decoy_inexact = div_oracle(A_DECOY, B_DECOY)
    assert not decoy_inexact and decoy_quot == 0x40000000, (
        f"oracle: decoy quotient expected 0x40000000, computed 0x{decoy_quot:08X}"
    )
    sqrt_near, sqrt_trunc = sqrt_six_candidates()
    decoy_values = {
        decoy_quot,
        decoy_trunc,
        sqrt_near,
        sqrt_trunc,
        A_DECOY,
        B_DECOY,
        trunc_result,  # what the RTZ decoy mode would produce
    }

    # Drive every input before any read; asynchronous reset asserted.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.is_sqrt.value = SEL_DIV
    dut.rm.value = RM_RNE
    dut.a.value = A_DECOY
    dut.b.value = B_DECOY

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert (busy, done) == (0, 0), (
        f"During reset expected busy=0 done=0, observed busy={busy} done={done}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # One idle edge after reset release.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert (busy, done) == (0, 0), (
        f"Idle after reset expected busy=0 done=0, observed busy={busy} done={done}"
    )

    # Present the request for a single acceptance edge E0.
    dut.is_sqrt.value = SEL_DIV
    dut.rm.value = RM_RNE
    dut.a.value = A_FOCAL
    dut.b.value = B_FOCAL
    dut.start.value = 1

    await RisingEdge(dut.clk)  # E0
    await Timer(1, unit="ns")

    # Deassert start and overwrite all captured inputs with legal decoys.
    dut.start.value = 0
    dut.a.value = A_DECOY
    dut.b.value = B_DECOY
    dut.rm.value = RM_RTZ
    dut.is_sqrt.value = SEL_SQRT

    # Sample each period after E0; period p is the interval (E(p-1), Ep].
    latency = None
    done_pulses = 0
    for period in range(1, TIMEOUT_EDGES + 1):
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert not (busy == 1 and done == 1), (
            f"Period {period}: expected busy and done not both 1, "
            f"observed busy={busy} done={done}"
        )
        if done == 1:
            latency = period
            done_pulses += 1
            break
        assert (busy, done) == (1, 0), (
            f"Period {period} before done: expected busy=1 done=0, "
            f"observed busy={busy} done={done}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert latency is not None, (
        f"Expected done within {TIMEOUT_EDGES} edges, none observed"
    )
    assert N_MIN <= latency <= N_MAX, (
        f"Expected numeric latency in [{N_MIN}, {N_MAX}], observed N={latency}"
    )

    # Focal witness: result and flags during the done period.
    result = int(dut.result.value)
    flags = int(dut.flags.value)

    assert result == exp_result, (
        f"1.0/3.0 RNE: expected result 0x{exp_result:08X}, observed 0x{result:08X}"
    )
    assert flags in LEGAL_FLAGS, (
        f"Expected flags in legal set, observed 0x{flags:02X}"
    )
    assert flags == exp_flags, (
        f"1.0/3.0 RNE: expected flags 0x{exp_flags:02X} (NX only), "
        f"observed 0x{flags:02X}"
    )
    assert (flags & 0x01) == 0x01, (
        f"Expected NX flags(0)=1, observed flags 0x{flags:02X}"
    )
    assert (flags & 0x1E) == 0x00, (
        f"Expected NV, DZ, OF, UF all 0, observed flags 0x{flags:02X}"
    )
    assert (result >> 31) == 0, (
        f"Expected positive sign, observed result 0x{result:08X}"
    )
    assert result != trunc_result, (
        f"Result must differ from truncated quotient 0x{trunc_result:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result not in decoy_values, (
        f"Result must not derive from decoy inputs, observed 0x{result:08X}"
    )

    # Values must hold until just before the edge ending the done period.
    await Timer(7, unit="ns")
    done = int(dut.done.value)
    assert done == 1, f"Expected done=1 for the whole done period, observed {done}"
    result_late = int(dut.result.value)
    flags_late = int(dut.flags.value)
    assert result_late == exp_result, (
        f"Late in done period: expected result 0x{exp_result:08X}, "
        f"observed 0x{result_late:08X}"
    )
    assert flags_late == exp_flags, (
        f"Late in done period: expected flags 0x{exp_flags:02X}, "
        f"observed 0x{flags_late:02X}"
    )

    # After the done period: idle, no further done pulse with start low.
    for k in range(1, 7):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        if done == 1:
            done_pulses += 1
        assert (busy, done) == (0, 0), (
            f"Period {k} after done: expected busy=0 done=0, "
            f"observed busy={busy} done={done}"
        )

    assert done_pulses == 1, (
        f"Expected exactly 1 done pulse, observed {done_pulses}"
    )
