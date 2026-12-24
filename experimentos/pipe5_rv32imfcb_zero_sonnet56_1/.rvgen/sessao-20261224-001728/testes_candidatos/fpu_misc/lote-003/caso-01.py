import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def unsupported_low_fp_op_drives_all_outputs_zero(dut):
    """An fp_op in the unsupported low range (0 to 8) zeroes all nine outputs."""
    fp_op = 0x08            # highest unsupported low code
    rm = 0x0                # valid rounding mode (RNE)
    a = 0xBF9E0419          # non-zero, distinct from b and x_src
    b = 0x40490FDB
    x_src = 0x89ABCDEF

    dut.fp_op.value = fp_op
    dut.rm.value = rm
    dut.a.value = a
    dut.b.value = b
    dut.x_src.value = x_src

    # Purely combinational unit: only let the logic settle.
    await Timer(1, unit="ns")

    observed = {
        "result": int(dut.result.value),
        "flags": int(dut.flags.value),
        "to_round": int(dut.to_round.value),
        "sign": int(dut.sign.value),
        "exp": dut.exp.value.to_signed(),
        "mant": int(dut.mant.value),
        "special": int(dut.special.value),
        "special_result": int(dut.special_result.value),
        "special_flags": int(dut.special_flags.value),
    }

    mismatches = [
        f"{name}: expected 0x0, observed {value:#x}"
        for name, value in observed.items()
        if value != 0
    ]

    assert not mismatches, (
        f"unsupported fp_op=0x{fp_op:02X} rm=0x{rm:X} a=0x{a:08X} "
        f"b=0x{b:08X} x_src=0x{x_src:08X}: " + "; ".join(mismatches)
    )
