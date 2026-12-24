import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

FP_OP_FSUB = 0x01
RM_RNE = 0x0

OPERAND_A = 0x40400000  # 3.0
OPERAND_B = 0x40A00000  # 5.0


def to_fixed(word):
    """Return a finite binary32 encoding as an integer in units of 2^-149."""
    negative = (word >> 31) & 0x1
    exponent = (word >> 23) & 0xFF
    fraction = word & 0x7FFFFF
    if exponent == 0:
        magnitude = fraction
    else:
        magnitude = (fraction | 0x800000) << (exponent - 1)
    return -magnitude if negative else magnitude


def fp_round_fields(value):
    """Return (sign, exp, mant) for a nonzero exact value in units of 2^-149."""
    sign = 1 if value < 0 else 0
    magnitude = abs(value)
    msb = magnitude.bit_length() - 1
    biased_exp = (msb - 149) + 127
    shift = msb - 26
    if shift > 0:
        mant = magnitude >> shift
        if magnitude & ((1 << shift) - 1):
            mant |= 0x1
    else:
        mant = magnitude << -shift
    return sign, biased_exp, mant


@cocotb.test()
async def test_fsub_negates_second_term(dut):
    """FSUB computes a - b, giving a negative result when b exceeds a."""
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = FP_OP_FSUB
    dut.rm.value = RM_RNE
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.c.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset, release, confirm idle.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    idle = (int(dut.busy.value), int(dut.done.value))
    assert idle == (0, 0), f"expected idle (busy, done) = (0, 0), observed {idle}"

    # Support: a single start pulse.
    await FallingEdge(dut.clk)
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    # Support: bounded wait for the done cycle.
    for _ in range(10):
        if int(dut.done.value) == 1:
            break
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
    assert int(dut.done.value) == 1, "expected done = 1 within 10 cycles, observed 0"

    exact_difference = to_fixed(OPERAND_A) - to_fixed(OPERAND_B)
    expected_sign, expected_exp, expected_mant = fp_round_fields(exact_difference)

    special = int(dut.special.value)
    assert special == 0, f"expected special = 0, observed {special}"

    flags = int(dut.special_flags.value)
    assert flags == 0x00, f"expected special_flags = 0x00, observed 0x{flags:02X}"

    sign = int(dut.sign.value)
    assert sign == expected_sign, f"expected sign = {expected_sign}, observed {sign}"

    exp = int(dut.exp.value)
    assert exp == expected_exp, f"expected exp = {expected_exp}, observed {exp}"

    mant = int(dut.mant.value)
    assert mant == expected_mant, (
        f"expected mant = 0x{expected_mant:07X}, observed 0x{mant:07X}"
    )
