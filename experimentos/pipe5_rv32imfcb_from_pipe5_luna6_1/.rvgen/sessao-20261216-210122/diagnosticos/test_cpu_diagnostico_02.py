import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_02(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    program = {
        0x00: 0x04000093,  # addi x1, x0, 0x40
        0x04: 0x02A00113,  # addi x2, x0, 0x2a
        0x08: 0x0020A023,  # sw x2, 0(x1)
        0x0C: 0x0000006F,  # jal x0, 0
    }

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(2, unit="ns")
    dut.rst.value = 0

    for _ in range(5):
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, 0x00000013)
        await Timer(1, unit="ns")
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert (
        int(dut.data_write.value) == 1
        and int(dut.data_addr.value) == 0x00000040
        and int(dut.data_width.value) == 0x2
        and int(dut.data_write_data.value) == 0x0000002A
    ), "Expected the store to expose address 0x00000040, word width 0x2, and data 0x0000002A"
