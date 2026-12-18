import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_05(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    program = {
        0x00000000: 0x02A00093,  # addi x1, x0, 42
        0x00000004: 0x00102023,  # sw x1, 0(x0)
    }
    observed_store = None

    for _ in range(12):
        await FallingEdge(dut.clk)
        address = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(address, 0x0000006F)  # jal x0, 0
        await Timer(1, unit="ns")

        if int(dut.data_write.value):
            observed_store = (
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )

    assert observed_store == (0x00000000, 0x2, 0x0000002A), (
        f"expected store (address=0x00000000, width=0x2, data=0x0000002A), "
        f"observed {observed_store}"
    )
