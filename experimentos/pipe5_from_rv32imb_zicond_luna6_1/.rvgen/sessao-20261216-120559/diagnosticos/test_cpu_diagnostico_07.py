import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_07(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    program = {
        0x00000000: 0x05A00093,  # addi x1, x0, 0x5a
        0x00000004: 0x00102023,  # sw x1, 0(x0)
        0x00000008: 0x0000006F,  # jal x0, 0
    }
    stores = []

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(2, unit="ns")
    dut.rst.value = 0

    for _ in range(12):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, 0x0000006F)
        dut.data_read_data.value = 0x00000000
        await Timer(1, unit="ns")

        if int(dut.data_write.value):
            stores.append(
                (
                    int(dut.data_addr.value),
                    int(dut.data_width.value),
                    int(dut.data_write_data.value),
                )
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert (0x00000000, 0x2, 0x0000005A) in stores, (
        f"Expected store (addr=0x00000000, width=0x2, data=0x0000005A); "
        f"observed {stores}"
    )
