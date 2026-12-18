import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add(dut):
    # Drive every input to a known value: ADD (op = "0000")
    dut.a.value = 0x0000000F
    dut.b.value = 0x00000001
    dut.op.value = 0x0
    # Purely combinational: let the result settle before reading it.
    await Timer(1, unit="ns")
    # Expected: 0x0000000F + 0x00000001 = 0x00000010
    assert int(dut.result.value) == 0x00000010, (
        f"expected result 0x00000010, observed {int(dut.result.value):08X}"
    )
