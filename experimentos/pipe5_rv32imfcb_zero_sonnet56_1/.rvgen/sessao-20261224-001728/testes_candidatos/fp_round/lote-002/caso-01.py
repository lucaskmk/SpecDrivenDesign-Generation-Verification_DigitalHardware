import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fp_round_special_selects_bypass_inputs(dut):
    """Asserting `special` routes the special inputs to result and flags."""
    special_result = 0xA5C35A3C
    special_flags = 0x15

    # Exact positive normal value (1.0), held for both observations.
    dut.sign.value = 0
    dut.exp.value = 127
    dut.mant.value = 0x4000000
    dut.rm.value = 0x0
    dut.special.value = 0
    dut.special_result.value = special_result
    dut.special_flags.value = special_flags

    await Timer(1, unit="ns")

    # Support witness: the numeric outputs differ from the bypass inputs.
    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert (result, flags) == (0x3F800000, 0x00), (
        f"numeric path: expected result=0x3F800000 flags=0x00, "
        f"observed result=0x{result:08X} flags=0x{flags:02X}"
    )

    # Focal change: only the selector moves from numeric to bypass.
    dut.special.value = 1

    await Timer(1, unit="ns")

    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert (result, flags) == (special_result, special_flags), (
        f"bypass path: expected result=0x{special_result:08X} "
        f"flags=0x{special_flags:02X}, "
        f"observed result=0x{result:08X} flags=0x{flags:02X}"
    )
