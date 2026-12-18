import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_and_result(dut):
    dut.a.value = 0xA53C0F96
    dut.b.value = 0x3C5AA369
    dut.alu_op.value = 0x2

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x24180300, (
        f"Expected AND result 0x24180300, observed 0x{observed:08X}"
    )
