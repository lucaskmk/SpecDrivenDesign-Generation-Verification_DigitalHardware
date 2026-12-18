import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_outputs(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.enable.value = 0
    dut.flush.value = 0
    dut.pc_in.value = 0x13579BDF
    dut.instr_in.value = 0xA5C3697E

    await Timer(1, unit="ns")

    assert (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    ) == (0x00000000, 0x00000013, 0), "Expected asynchronous reset outputs (0x00000000, 0x00000013, 0)"
