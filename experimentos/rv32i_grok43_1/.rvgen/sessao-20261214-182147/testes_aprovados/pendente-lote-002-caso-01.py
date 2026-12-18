import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_jal_pc_update(dut):
    program = assemble_rv32i(
        "jal x0, target\n"
        "addi x0, x0, 0\n"
        "target: jal x0, target"
    )

    clock = Clock(dut.clk, 10, units="ns")
    cocotb.start_soon(clock.start())

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # First clock reaches address 0 (JAL)
    dut.instr_data.value = program[0]
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After JAL execution, instr_addr must be target (8) not pc+4 (4)
    assert int(dut.instr_addr.value) == 0x00000008
