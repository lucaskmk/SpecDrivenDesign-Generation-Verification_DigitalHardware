import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fmv_x_w_ignores_operand2(dut):
    dut.operation.value = 0x09
    dut.operand1.value = 0x7FC12345
    dut.rounding_mode.value = 0x0

    for operand2 in (0x00000000, 0xFF800001):
        dut.operand2.value = operand2
        await Timer(1, unit="ns")

        result = int(dut.result.value)
        flags = int(dut.flags.value)
        assert result == 0x7FC12345, (
            f"operand2=0x{operand2:08X}: expected result=0x7FC12345, "
            f"observed 0x{result:08X}"
        )
        assert flags == 0x00, (
            f"operand2=0x{operand2:08X}: expected flags=0x00, "
            f"observed 0x{flags:02X}"
        )
