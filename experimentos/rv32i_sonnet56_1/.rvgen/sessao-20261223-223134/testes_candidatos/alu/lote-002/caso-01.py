import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def add_discards_carry_out_of_msb(dut):
    """ADD returns only the low 32 bits when the sum exceeds 32 bits."""
    op = 0x0
    a = 0xFFFFFFFF
    b = 0x00000001
    expected = (a + b) & 0xFFFFFFFF

    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = op
    await Timer(1, unit="ns")

    observed = dut.result.value
    assert observed == expected, (
        f"alu_op=0x{op:X} a=0x{a:08X} b=0x{b:08X}: "
        f"expected 0x{expected:08X}, observed {observed}"
    )
