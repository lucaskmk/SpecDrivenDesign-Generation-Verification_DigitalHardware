import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_compressed_instruction_advances_pc_by_two(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    dut.rst.value = 1
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    program = assemble_rv32imcb_zicond_zicsr("c.nop")
    dut.instr_data.value = program[0]

    dut.rst.value = 0
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr=0x00000000 after reset deassertion, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 2, (
        f"expected compressed instruction to advance instr_addr to 0x00000002, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
