import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fclass_signaling_nan(dut):
    dut.operation.value = 0x08
    dut.operand1.value = 0x7F812345
    dut.operand2.value = 0x00000000
    dut.rounding_mode.value = 0x0

    await Timer(1, unit="ns")

    observed = (int(dut.result.value), int(dut.flags.value))
    expected = (0x00000100, 0x00)
    assert observed == expected, (
        f"Expected result=0x{expected[0]:08X}, flags=0x{expected[1]:02X}; "
        f"observed result=0x{observed[0]:08X}, flags=0x{observed[1]:02X}"
    )
