import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_unstalled_sequential_fetch(dut):
    program = assemble_rv32imb_zicond("""
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 0

    for edge in range(1, 9):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        observed = int(dut.instr_addr.value)
        expected = edge * 4
        assert observed == expected, (
            f"After edge {edge}, expected instr_addr 0x{expected:08X}, "
            f"observed 0x{observed:08X}"
        )
        dut.instr_data.value = program[observed]
