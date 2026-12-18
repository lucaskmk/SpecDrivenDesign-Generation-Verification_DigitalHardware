import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_store_reaches_mem(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    store_seen = False
    for _ in range(8):
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = 0x00002023 if pc == 0 else 0x0000006F
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.data_write.value):
            store_seen = True

    assert store_seen, "Expected the valid SW at PC 0 to assert data_write in MEM"
