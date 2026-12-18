import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def reset_sets_ready(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.consume.value = 0
    dut.operation.value = 0x0C
    dut.operand1.value = 0x00000000
    dut.operand2.value = 0x00000000
    dut.rounding_mode.value = 0x0

    await Timer(1, unit="ns")
    observed = int(dut.ready.value)
    assert observed == 1, f"Expected ready=1 during reset, observed {observed}"
