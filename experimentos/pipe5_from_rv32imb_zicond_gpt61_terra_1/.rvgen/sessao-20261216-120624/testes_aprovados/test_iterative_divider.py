import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_sets_ready(dut):
    dut.clk.value = 0
    dut.start.value = 0
    dut.funct3.value = 0x0
    dut.dividend.value = 0x00000000
    dut.divisor.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    observed = int(dut.ready.value)
    assert observed == 1, f"Expected ready=1 during reset, observed {observed}"
