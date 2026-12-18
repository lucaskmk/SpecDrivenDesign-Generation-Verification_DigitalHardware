import cocotb
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_blt_failure_store(dut):
    prog = assemble_rv32i(
        "addi x1, x0, 0x100\n"
        "addi x2, x0, 0x12345678\n"
        "blt x0, x1, do_store\n"
        "addi x0, x0, 0\n"
        "do_store: sw x2, 5(x1)\n"
        "done: jal x0, done"
    )
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Execute setup instructions
    for pc in range(0, 12, 4):
        instr = prog.get(pc, 0x00000000)
        dut.instr_data.value = instr
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # At PC 0xC (do_store: SW) verify store bus signals
    instr = prog.get(0xC, 0x00000000)
    dut.instr_data.value = instr
    await Timer(1, unit="ns")
    assert int(dut.data_addr.value) == 0x00000105
    assert int(dut.data_write.value) == 1
    assert int(dut.data_width.value) == 0x2
    assert int(dut.data_write_data.value) == 0x12345678
