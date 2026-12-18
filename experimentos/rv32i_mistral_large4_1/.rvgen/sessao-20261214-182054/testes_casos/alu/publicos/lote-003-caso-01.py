import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def alu_and_result(dut):
    # Drive all inputs to defined values: AND selector ("0010") with two
    # 32-bit operands that share some but not all bits.
    dut.a.value = 0xAAAAAAAA
    dut.b.value = 0xCCCCCCCC
    dut.alu_ctrl.value = 0x2  # "0010" = AND
    await Timer(1, unit="ns")  # allow combinational settling

    # Bitwise AND of the driven operands: 0xAAAAAAAA AND 0xCCCCCCCC.
    expected = 0x88888888
    result = int(dut.result.value)
    assert result == expected, f"AND: expected 0x88888888, got {hex(result)}"
    assert result != 0x00000000, f"AND result must be nonzero, got {hex(result)}"
    assert result != 0xAAAAAAAA, f"AND result must differ from a, got {hex(result)}"
    assert result != 0xCCCCCCCC, f"AND result must differ from b, got {hex(result)}"
    assert int(dut.zero.value) == 0, f"zero must be '0' for nonzero result, got {int(dut.zero.value)}"
