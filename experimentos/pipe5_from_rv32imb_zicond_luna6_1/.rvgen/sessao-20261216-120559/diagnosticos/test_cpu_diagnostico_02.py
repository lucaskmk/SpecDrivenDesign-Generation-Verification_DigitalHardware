import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_store_reaches_mem_stage(dut):
    nop = 0x00000013
    program = {
        0x00000000: (0x5A << 20) | (1 << 7) | 0x13,  # ADDI x1, x0, 0x5A
        0x00000004: (1 << 20) | (2 << 12) | 0x23,  # SW x1, 0(x0)
    }

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = nop
    dut.data_read_data.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Supply each instruction for the PC that will be captured at the next edge.
    for _ in range(4):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, nop)
        await Timer(1, unit="ns")
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    observed = (
        int(dut.data_write.value),
        int(dut.data_addr.value),
        int(dut.data_width.value),
        int(dut.data_write_data.value),
    )
    expected = (1, 0x00000000, 0x2, 0x0000005A)
    assert observed == expected, f"expected MEM store {expected}, observed {observed}"
