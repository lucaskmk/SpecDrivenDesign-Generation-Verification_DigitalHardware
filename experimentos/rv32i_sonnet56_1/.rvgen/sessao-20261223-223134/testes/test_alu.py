import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_add(dut):
    """Smoke test: ADD drives the sum of a and b on result."""
    a = 0x00000005
    b = 0x00000007
    op = 0x0
    expected = 0x0000000C

    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = op
    await Timer(1, unit="ns")

    assert dut.result.value == expected, (
        f"alu_op=0x{op:X} a=0x{a:08X} b=0x{b:08X}: "
        f"expected 0x{expected:08X}, observed {dut.result.value}"
    )
