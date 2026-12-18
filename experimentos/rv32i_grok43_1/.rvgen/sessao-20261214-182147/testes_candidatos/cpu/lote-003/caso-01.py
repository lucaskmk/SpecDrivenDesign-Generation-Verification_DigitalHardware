import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_register_write_selection_op_op_imm(dut):
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "addi x1, x0, 5\n"
        "add x2, x1, x0\n"
        "jal x0, halt\n"
        "halt: jal x0, halt\n"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    clock = Clock(dut.clk, 10, units="ns")
    cocotb.start_soon(clock.start())

    expected_pcs = [0x00000000, 0x00000004, 0x00000008, 0x0000000C, 0x00000010]
    for i, exp_pc in enumerate(expected_pcs):
        assert int(dut.instr_addr.value) == exp_pc
        instr = program.get(exp_pc, 0x00000000)
        dut.instr_data.value = instr
        assert int(dut.data_write.value) == 0
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000010
