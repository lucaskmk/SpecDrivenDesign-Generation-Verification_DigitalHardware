import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_add(dut):
    # Drive every input to a known value
    dut.operand_a.value = 0x00000001
    dut.operand_b.value = 0x00000002
    dut.operation.value = 0x0  # "0000" = add
    await Timer(1, unit="ns")
    expected = 0x00000003
    observed = int(dut.result.value)
    assert observed == expected, f"expected {expected:#010x}, observed {observed:#010x}"
