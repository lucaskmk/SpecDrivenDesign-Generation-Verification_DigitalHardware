import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def decode_normal(word):
    """Return (sign, significand, scale) with |value| = significand * 2**scale."""
    sign = (word >> 31) & 0x1
    biased = (word >> 23) & 0xFF
    fraction = word & 0x7FFFFF
    assert 0 < biased < 0xFF, f"model expects a normal operand, got 0x{word:08X}"
    return sign, fraction | 0x800000, biased - 150


def model_product(a, b):
    """Exact integer model of a*b in the fp_round input format."""
    sign_a, sig_a, scale_a = decode_normal(a)
    sign_b, sig_b, scale_b = decode_normal(b)

    magnitude = sig_a * sig_b
    top = magnitude.bit_length() - 1
    exponent = top + scale_a + scale_b + 127

    shift = top - 26
    if shift > 0:
        mant = magnitude >> shift
        if magnitude & ((1 << shift) - 1):
            mant |= 0x1
    else:
        mant = magnitude << -shift

    return sign_a ^ sign_b, exponent, mant


@cocotb.test()
async def test_fmul_reports_normalized_product(dut):
    """FMUL returns the product a*b in the fp_round input format."""
    operand_a = 0x40400000  # 3.0
    operand_b = 0x40A00000  # 5.0

    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = 0x00
    dut.rm.value = 0x0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.c.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for _ in range(2):
        await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await FallingEdge(dut.clk)

    dut.fp_op.value = 0x02
    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.c.value = 0x00000000
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.start.value = 0

    for _ in range(20):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            break
    else:
        assert False, "FMUL: expected done = 1 within 20 cycles, observed done = 0"

    special = int(dut.special.value)
    assert special == 0, f"FMUL 3*5: expected special = 0, observed {special}"

    flags = int(dut.special_flags.value)
    assert flags == 0x00, (
        f"FMUL 3*5: expected special_flags = 0x00, observed 0x{flags:02X}"
    )

    expected_sign, expected_exp, expected_mant = model_product(operand_a, operand_b)

    observed_sign = int(dut.sign.value)
    raw_exp = int(dut.exp.value) & 0xFFF
    observed_exp = raw_exp - 0x1000 if raw_exp & 0x800 else raw_exp
    observed_mant = int(dut.mant.value)

    assert observed_sign == expected_sign, (
        f"FMUL 3*5: expected sign = {expected_sign}, observed {observed_sign}"
    )
    assert observed_exp == expected_exp, (
        f"FMUL 3*5: expected exp = {expected_exp}, observed {observed_exp}"
    )
    assert observed_mant == expected_mant, (
        f"FMUL 3*5: expected mant = 0x{expected_mant:07X}, "
        f"observed 0x{observed_mant:07X}"
    )
