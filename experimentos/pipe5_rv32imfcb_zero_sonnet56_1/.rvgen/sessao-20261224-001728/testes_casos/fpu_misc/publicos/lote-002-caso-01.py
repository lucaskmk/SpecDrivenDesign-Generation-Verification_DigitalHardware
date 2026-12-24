import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def mv_w_x_copies_x_src_to_result(dut):
    """MV_W_X copies x_src bit for bit to result, with no flags and no fp_round request."""
    fp_op_mv_w_x = 0x13
    rm_rne = 0x0
    # Asymmetric pattern with the sign bit set, unlike either FP operand.
    x_src = 0x8A5C3F17
    # Distinct non-zero positive operands expose wrong selection or sign injection.
    a = 0x3F812345
    b = 0x40654321

    dut.fp_op.value = fp_op_mv_w_x
    dut.rm.value = rm_rne
    dut.a.value = a
    dut.b.value = b
    dut.x_src.value = x_src

    await Timer(1, unit="ns")

    expected_outputs = (
        ("result", x_src),
        ("flags", 0x00),
        ("to_round", 0),
        ("sign", 0),
        ("exp", 0x000),
        ("mant", 0x0000000),
        ("special", 0),
        ("special_result", 0x00000000),
        ("special_flags", 0x00),
    )

    for name, expected in expected_outputs:
        observed = int(getattr(dut, name).value)
        assert observed == expected, (
            f"MV_W_X {name}: expected 0x{expected:X}, observed 0x{observed:X} "
            f"(x_src=0x{x_src:08X}, a=0x{a:08X}, b=0x{b:08X})"
        )
