import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fp_div_sqrt_unit_diagnostico_01(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.sqrt_mode.value = 0
    dut.rm.value = 0
    dut.operand_a.value = 0
    dut.operand_b.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    dut.operand_a.value = 0x40C00000  # 6.0
    dut.operand_b.value = 0x40000000  # 2.0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    completed = False
    for _ in range(40):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert (
        completed
        and int(dut.busy.value) == 0
        and int(dut.result.value) == 0x40400000
        and int(dut.flags.value) == 0
    ), "6.0 / 2.0 should complete as 3.0 (0x40400000) with flags 0x00"
