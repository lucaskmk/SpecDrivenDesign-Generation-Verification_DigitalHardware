import cocotb
from cocotb.triggers import RisingEdge, Timer
from cocotb.clock import Clock
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_beq_equality_boundary(dut):
    program = assemble_rv32i(
        "addi x1, x0, 1\n"
        "addi x2, x0, 1\n"
        "beq x1, x2, taken\n"
        "addi x3, x0, 0\n"
        "jal x0, end\n"
        "taken: addi x3, x0, 1\n"
        "end: sw x3, 0(x0)\n"
        "jal x0, end"
    )
    mem = {addr: word for addr, word in program.items()}

    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0

    store_seen = False
    for _ in range(20):
        pc = int(dut.instr_addr.value)
        if pc in mem:
            dut.instr_data.value = mem[pc] & 0xffffffff
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if int(dut.data_write.value) == 1:
            assert int(dut.data_write.value) == 1, "expected data_write=1 observed %d" % int(dut.data_write.value)
            assert int(dut.data_write_data.value) == 0x00000001, "expected data_write_data=0x00000001 observed 0x%08x" % int(dut.data_write_data.value)
            store_seen = True
            break

        # diagnostic internal reads for hypothesis discrimination
        _ = int(dut.alu_op.value)
        _ = int(dut.alu_zero.value)
        _ = int(dut.alu_result.value)
        _ = int(dut.branch.value)
        _ = int(dut.pc_src.value)

    assert store_seen, "store never observed"
