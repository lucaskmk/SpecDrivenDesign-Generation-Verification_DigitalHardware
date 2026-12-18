import cocotb
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_beq_store_offset5(dut):
    program = assemble_rv32i(
        "addi x5, x0, 0x100\n"
        "addi x3, x0, 0xdeadbeef\n"
        "sw x3, 5(x5)\n"
        "done: jal x0, done"
    )
    mem = {addr: word for addr, word in program.items()}

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0

    for _ in range(60):
        pc = int(dut.instr_addr.value)
        if pc in mem:
            dut.instr_data.value = mem[pc]
        else:
            dut.instr_data.value = 0x00000000
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if int(dut.data_write.value) == 1:
            assert int(dut.data_addr.value) == 0x00000105
            assert int(dut.data_width.value) == 0x2
            assert int(dut.data_write_data.value) == 0xdeadbeef
            break
