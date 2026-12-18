import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sub_modular_difference(dut):
    dut.a.value = 0x12345678
    dut.b.value = 0x00000123
    dut.alu_op.value = 0x1

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = 0x12345555
    assert observed == expected, (
        f"Expected SUB result 0x{expected:08X}, observed 0x{observed:08X}"
    )
