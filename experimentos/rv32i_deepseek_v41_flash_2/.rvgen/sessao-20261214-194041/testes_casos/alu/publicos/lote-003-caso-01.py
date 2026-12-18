import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_sll_discards_shifted_out_bits(dut):
    """SLL is a logical left shift: bits shifted past bit 31 are discarded, not rotated."""
    a = 0x8000000F
    b = 0x00000012  # low five bits = 18
    alu_op = 0x1    # SLL

    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = alu_op
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = 0x003C0000
    rotate_left = 0x003E0000

    assert observed == expected, (
        f"SLL: expected result 0x{expected:08X}, observed 0x{observed:08X}"
    )
    assert observed != rotate_left, (
        f"SLL: result 0x{observed:08X} equals rotate-left value 0x{rotate_left:08X}; "
        "bits shifted past bit 31 must be discarded"
    )
    assert int(dut.zero.value) == 0, (
        f"SLL: expected zero 0, observed {int(dut.zero.value)}"
    )

    # Output validity: result must be fully defined binary, zero must be '0' or '1'
    result_str = str(dut.result.value)
    assert all(c in '01' for c in result_str), (
        f"SLL: result contains non-binary characters: {result_str}"
    )
    zero_str = str(dut.zero.value)
    assert zero_str in ('0', '1'), (
        f"SLL: zero is not a defined logic value: {zero_str}"
    )
