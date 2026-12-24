import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    """Smoke test: ADD (alu_op = 0x0) of two known operands reaches result."""
    a = 0xF0F0A5C3
    b = 0x0000FF07
    expected = (a + b) & 0xFFFFFFFF  # 0xF0F1A4CA

    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD a=0x{a:08X} b=0x{b:08X} alu_op=0x0: "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
