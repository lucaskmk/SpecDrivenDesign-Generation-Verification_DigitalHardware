import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def reset_outputs_are_zero(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.sqrt_mode.value = 0
    dut.rm.value = 0x0
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000000

    await Timer(1, unit="ns")

    assert (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
        int(dut.flags.value),
    ) == (0, 0, 0x00000000, 0x00), "Reset outputs should be idle and zero"
