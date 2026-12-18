import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_fetch_pc_stable_across_falling_edge(dut):
    program = assemble_rv32imb_zicond("""
        addi x0, x0, 0
        addi x0, x0, 0
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    reset_pc = int(dut.instr_addr.value)
    assert reset_pc == 0x00000000, (
        f"Expected reset PC 0x00000000, observed 0x{reset_pc:08X}"
    )
    dut.instr_data.value = program[reset_pc]
    dut.rst.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    before = int(dut.instr_addr.value)
    assert before == 0x00000004, (
        f"Expected sequential PC 0x00000004, observed 0x{before:08X}"
    )
    dut.instr_data.value = program[before]

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    after = int(dut.instr_addr.value)
    assert after == before, (
        f"Expected PC 0x{before:08X} after falling edge, observed 0x{after:08X}"
    )
