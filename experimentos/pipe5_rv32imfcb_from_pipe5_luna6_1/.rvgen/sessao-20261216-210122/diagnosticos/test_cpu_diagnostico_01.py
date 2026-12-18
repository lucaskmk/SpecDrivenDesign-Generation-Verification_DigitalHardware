import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_01(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00002023  # sw x0, 0(x0)
    dut.data_read_data.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    dut.rst.value = 0

    for _ in range(3):
        await RisingEdge(dut.clk)

    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 1, (
        f"Expected a valid store in MEM (data_write=1), "
        f"observed data_write={int(dut.data_write.value)}"
    )
