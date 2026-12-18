import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    # Drive every input of the alu entity to a known value (combinational, no clock).
    dut.a.value = 0xF0000003
    dut.b.value = 0x00000006
    dut.alu_op.value = 0x0  # ADD

    # Settle check point: 1 ns after the last input change.
    await Timer(1, unit="ns")

    got = int(dut.result.value)
    expected = 0xF0000009
    assert got == expected, f"ADD expected 0x{expected:08X}, observed 0x{got:08X}"
