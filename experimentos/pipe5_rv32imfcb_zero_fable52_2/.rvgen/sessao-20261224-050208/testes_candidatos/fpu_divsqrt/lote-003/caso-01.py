import math
import struct

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


# Rounding mode codes (3-bit port, written as small hex integers).
RM_RNE = 0x0
RM_RUP = 0x3

# Focal stimulus: sqrt(9.0) = 3.0, exact, positive normal radicand.
RADICAND = 0x41100000       # 9.0
DIVISOR = 0x40000000        # 2.0 (ordinary positive normal, must be ignored)

# Decoys applied after the acceptance edge.
DECOY_A = 0x41800000        # 16.0
DECOY_B = 0x40800000        # 4.0
DECOY_RM = RM_RUP
DECOY_IS_SQRT = 0           # opposite selector (division)

NUMERIC_N_MIN = 24
NUMERIC_N_MAX = 34
MAX_EDGES = 40
IDLE_PERIODS_AFTER = 6


def f32_to_bits(value):
    """Pack a Python float into its binary32 bit pattern."""
    return struct.unpack("<I", struct.pack("<f", value))[0]


def bits_to_f32(bits):
    """Unpack a binary32 bit pattern into a Python float."""
    return struct.unpack("<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]


def exact_sqrt_bits(bits):
    """Exact square root of a positive normal perfect-square binary32 value.

    Uses integer arithmetic on the significand; fails if the root is inexact.
    """
    exp_field = (bits >> 23) & 0xFF
    frac = bits & 0x7FFFFF
    assert (bits >> 31) == 0 and 1 <= exp_field <= 254, (
        f"Radicand 0x{bits:08X} is not a positive normal value"
    )
    mant = (1 << 23) | frac
    exp2 = exp_field - 150          # value = mant * 2^exp2
    if exp2 % 2 != 0:
        mant <<= 1
        exp2 -= 1
    root = math.isqrt(mant)
    assert root * root == mant, (
        f"Radicand 0x{bits:08X} is not a perfect square"
    )
    return f32_to_bits(float(root) * (2.0 ** (exp2 // 2)))


@cocotb.test()
async def test_fpu_divsqrt_sqrt_exact_perfect_square(dut):
    """Accepted sqrt of a perfect square: numeric latency, one done pulse,
    exact positive root and all flags clear (selector captured at E0)."""

    # ---- Independent expected values --------------------------------
    expected = exact_sqrt_bits(RADICAND)
    assert expected == 0x40400000, (
        f"Oracle self-check: expected 0x40400000, computed 0x{expected:08X}"
    )
    # Values the result must NOT be (quotients / decoy-derived values).
    quotient_captured = f32_to_bits(bits_to_f32(RADICAND) / bits_to_f32(DIVISOR))
    quotient_decoy_b = f32_to_bits(bits_to_f32(RADICAND) / bits_to_f32(DECOY_B))
    quotient_decoys = f32_to_bits(bits_to_f32(DECOY_A) / bits_to_f32(DECOY_B))
    sqrt_decoy = exact_sqrt_bits(DECOY_A)
    wrong_values = {
        "quotient of captured inputs": quotient_captured,
        "captured radicand over decoy divisor": quotient_decoy_b,
        "quotient of decoy inputs": quotient_decoys,
        "square root of decoy radicand": sqrt_decoy,
    }
    for name, value in wrong_values.items():
        assert value != expected, (
            f"Stimulus does not discriminate: {name} 0x{value:08X} equals "
            f"expected root 0x{expected:08X}"
        )

    # ---- Drive every input before any read; asynchronous reset ------
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.rm.value = RM_RNE
    dut.a.value = 0x3F800000
    dut.b.value = 0x3F800000

    # Single free-running clock.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert (busy, done) == (0, 0), (
        f"With rst=1 expected busy=0 done=0, observed busy={busy} done={done}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # One idle period after reset release.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert (busy, done) == (0, 0), (
        f"Idle after reset expected busy=0 done=0, observed busy={busy} done={done}"
    )

    # ---- Present the square-root request for exactly one edge -------
    dut.is_sqrt.value = 1
    dut.rm.value = RM_RNE
    dut.a.value = RADICAND
    dut.b.value = DIVISOR
    dut.start.value = 1

    await RisingEdge(dut.clk)          # acceptance edge E0
    await Timer(1, unit="ns")

    # Deassert start and overwrite all captured inputs with decoys.
    dut.start.value = 0
    dut.is_sqrt.value = DECOY_IS_SQRT
    dut.rm.value = DECOY_RM
    dut.a.value = DECOY_A
    dut.b.value = DECOY_B

    # ---- Observe periods 1..N (sample 1 ns after each edge) ---------
    # The sample taken after edge E(k-1) lies in period k = (E(k-1), Ek].
    latency = None
    done_count = 0
    period = 1
    while True:
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert not (busy == 1 and done == 1), (
            f"Period {period}: busy and done must never both be 1, "
            f"observed busy={busy} done={done}"
        )
        if done == 1:
            done_count += 1
            latency = period
            break
        assert busy == 1, (
            f"Period {period}: expected busy=1 done=0 before completion, "
            f"observed busy={busy} done={done}"
        )
        assert period < MAX_EDGES, (
            f"done not seen within {MAX_EDGES} periods after acceptance "
            f"(expected latency {NUMERIC_N_MIN}..{NUMERIC_N_MAX})"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        period += 1

    assert NUMERIC_N_MIN <= latency <= NUMERIC_N_MAX, (
        f"Numeric-class latency expected {NUMERIC_N_MIN}..{NUMERIC_N_MAX}, "
        f"observed N={latency}"
    )

    # ---- Focal witness: result and flags in the done period ---------
    result = int(dut.result.value)
    flags = int(dut.flags.value)

    for name, value in wrong_values.items():
        assert result != value, (
            f"result 0x{result:08X} equals the {name} (0x{value:08X}); "
            f"expected exact root 0x{expected:08X}"
        )
    assert result == expected, (
        f"sqrt(0x{RADICAND:08X}) expected result 0x{expected:08X}, "
        f"observed 0x{result:08X}"
    )
    assert flags == 0x00, (
        f"Exact square root expected flags 0x00, observed 0x{flags:02X}"
    )

    # ---- After the done period: idle, no second done ----------------
    for i in range(1, IDLE_PERIODS_AFTER + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        if done == 1:
            done_count += 1
        assert (busy, done) == (0, 0), (
            f"Idle period {i} after done: expected busy=0 done=0, "
            f"observed busy={busy} done={done}"
        )

    assert done_count == 1, (
        f"Expected exactly 1 done period, observed {done_count}"
    )
