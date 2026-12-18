import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_06(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    program = {
        0x00000000: 0x00002023,  # sw x0, 0(x0)
        0x00000004: 0x0000006F,  # jal x0, 0
    }
    stores = []

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(12, unit="ns")
    dut.rst.value = 0

    for _ in range(12):
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, 0x0000006F)

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.data_write.value):
            stores.append(
                (
                    int(dut.data_addr.value),
                    int(dut.data_width.value),
                    int(dut.data_write_data.value),
                )
            )

    assert stores == [(0x00000000, 0x2, 0x00000000)], (
        f"expected one word store at 0x00000000 with data 0x00000000; observed {stores}"
    )
