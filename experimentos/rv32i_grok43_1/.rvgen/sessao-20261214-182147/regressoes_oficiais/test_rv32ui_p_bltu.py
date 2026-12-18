import cocotb
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_bltu_unsigned_branch_store(dut):
    prog = assemble_rv32i('''
        addi x1, x0, 1
        addi x2, x0, 2
        bltu x1, x2, take
        addi x3, x0, 0
        jal x0, done
    take:
        addi x3, x0, 1
    done:
        sw x3, 0(x0)
    halt:
        jal x0, halt
    ''')
    mem = {addr: word for addr, word in prog.items()}

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0

    store_seen = False
    for _ in range(20):
        pc = int(dut.instr_addr.value)
        instr = mem.get(pc, 0x00000000)
        dut.instr_data.value = instr
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if int(dut.data_write.value) == 1:
            assert int(dut.data_addr.value) == 0x00000000
            assert int(dut.data_width.value) == 0x2
            assert int(dut.data_write_data.value) == 0x00000001
            store_seen = True
            break

    assert store_seen
