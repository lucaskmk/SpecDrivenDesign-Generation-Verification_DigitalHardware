import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def mv_x_w_passes_a_bit_for_bit(dut):
    """MV_X_W returns a unmodified: no sign injection, no NaN canonicalization."""
    fp_op_mv_x_w = 0x12
    rm_rne = 0x0
    a_value = 0x7FA5C3E1  # positive signaling NaN with a distinctive payload
    b_value = 0xC0490FDB  # negative, so an injected sign would be visible
    x_value = 0x13579BDF

    dut.fp_op.value = fp_op_mv_x_w
    dut.rm.value = rm_rne
    dut.a.value = a_value
    dut.b.value = b_value
    dut.x_src.value = x_value

    await Timer(1, unit="ns")

    observed_result = int(dut.result.value)
    assert observed_result == a_value, (
        f"MV_X_W result: expected 0x{a_value:08X}, observed 0x{observed_result:08X}"
    )

    zero_outputs = (
        ("flags", dut.flags),
        ("to_round", dut.to_round),
        ("sign", dut.sign),
        ("mant", dut.mant),
        ("special", dut.special),
        ("special_result", dut.special_result),
        ("special_flags", dut.special_flags),
    )
    for name, signal in zero_outputs:
        observed = int(signal.value)
        assert observed == 0, f"MV_X_W {name}: expected 0x0, observed 0x{observed:X}"

    observed_exp = dut.exp.value.to_signed()
    assert observed_exp == 0, f"MV_X_W exp: expected 0, observed {observed_exp}"
