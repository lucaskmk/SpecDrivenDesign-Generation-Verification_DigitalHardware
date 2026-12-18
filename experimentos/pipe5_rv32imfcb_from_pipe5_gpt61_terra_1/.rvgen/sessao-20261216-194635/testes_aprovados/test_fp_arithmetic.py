import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fadd_smoke(dut):
    dut.operation.value = 0x00
    dut.operand1.value = 0x3F800000
    dut.operand2.value = 0x40000000
    dut.operand3.value = 0x00000000
    dut.rounding_mode.value = 0x0

    await Timer(1, unit="ns")

    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert (result, flags) == (0x40400000, 0x00), (
        f"Expected result=0x40400000 flags=0x00; "
        f"observed result=0x{result:08X} flags=0x{flags:02X}"
    )
