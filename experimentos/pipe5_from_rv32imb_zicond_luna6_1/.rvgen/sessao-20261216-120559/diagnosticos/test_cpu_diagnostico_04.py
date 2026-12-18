import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_store_reaches_mem_bus(dut):
    nop = 0x00000013
    program = {0x00000000: 0x00002623}  # sw x0, 12(x0)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = nop
    dut.data_read_data.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    for _ in range(3):
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, nop)
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert (
        int(dut.data_write.value) == 1
        and int(dut.data_addr.value) == 0x0000000C
        and int(dut.data_width.value) == 0x2
        and int(dut.data_write_data.value) == 0x00000000
    ), "Expected MEM bus for sw x0, 12(x0): write=1, addr=0x0000000C, width=0x2, data=0x00000000"
