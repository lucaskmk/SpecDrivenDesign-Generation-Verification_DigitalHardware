import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    """Smoke test: ADD of a=0x00000005 and b=0x00000003 must give 0x00000008."""
    # Drive every input to a known value (alu has no clk or rst port)
    dut.a.value = 0x00000005
    dut.b.value = 0x00000003
    dut.alu_op.value = 0x0  # ADD

    # Let the combinational logic settle before sampling
    await Timer(1, unit="ns")

    expected = 0x00000008
    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD alu_op=0x0 a=0x00000005 b=0x00000003: "
        f"expected result=0x{expected:08X}, observed 0x{observed:08X}"
    )
