import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fclass_positive_zero(dut):
    dut.operation.value = 0x08
    dut.operand1.value = 0x00000000
    dut.operand2.value = 0x12345678
    dut.rounding_mode.value = 0x0

    await Timer(1, unit="ns")

    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert result == 0x00000010, (
        f"Expected result=0x00000010; observed result=0x{result:08X}"
    )
    assert flags == 0x00, (
        f"Expected flags=0x00; observed flags=0x{flags:02X}"
    )
