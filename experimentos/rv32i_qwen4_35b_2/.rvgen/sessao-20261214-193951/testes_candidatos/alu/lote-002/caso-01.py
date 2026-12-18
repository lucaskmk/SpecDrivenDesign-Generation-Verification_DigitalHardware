import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_utype_pass_through(dut):
    # U-type pass-through (LUI selector, alu_sel = 0xA): the result port must
    # reproduce the second operand verbatim on all 32 bits. The operand pattern
    # sets bits across the entire word width, both inside and outside the
    # twelve-bit immediate field, with zeros interleaved everywhere, so a
    # masked, sign-handled, zero-handled, or op_a-combined result all differ.
    # op_a is driven with a distinct non-zero pattern to prove it is irrelevant.
    op_a = 0x5A5A5A5A  # distinct non-zero first operand
    op_b = 0xA5A5A5A5  # bits set in every bit region, low 12 bits = 0x5A5
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    dut.alu_sel.value = 0xA
    await Timer(1, unit="ns")
    expected = op_b
    observed = int(dut.result.value)
    assert observed == expected, (
        f"U-type pass-through mismatch: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
