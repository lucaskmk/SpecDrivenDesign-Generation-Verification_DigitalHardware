import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def sgnjn_injects_inverted_sign_of_b(dut):
    """SGNJN takes the magnitude from a and the inverted sign bit from b."""
    fp_op_sgnjn = 0x0A
    rm_rne = 0x0
    operand_a = 0x3F812345  # positive, finite, nonzero
    operand_b = 0x40654321  # positive, finite, different magnitude
    x_source = 0x13579BDF   # distinct nonzero value, unused by SGNJN

    # b is positive, so the injected sign is negative and the magnitude is a's.
    expected_result = 0xBF812345

    dut.fp_op.value = fp_op_sgnjn
    dut.rm.value = rm_rne
    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.x_src.value = x_source

    await Timer(1, unit="ns")

    observed_result = int(dut.result.value)
    assert observed_result == expected_result, (
        f"SGNJN result: expected 0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X}"
    )

    observed_exp = dut.exp.value.to_signed()
    assert observed_exp == 0, f"SGNJN exp: expected 0, observed {observed_exp}"

    inactive_outputs = (
        ("flags", dut.flags),
        ("to_round", dut.to_round),
        ("sign", dut.sign),
        ("mant", dut.mant),
        ("special", dut.special),
        ("special_result", dut.special_result),
        ("special_flags", dut.special_flags),
    )
    for name, signal in inactive_outputs:
        observed = int(signal.value)
        assert observed == 0x0, (
            f"SGNJN {name}: expected 0x0, observed 0x{observed:X}"
        )
