import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_falling_edge_preserves_pc(dut):
    program = assemble_rv32imcb_zicond_zicsr("""
        addi x1, x0, 1
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start(start_high=True))
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"Expected reset PC 0x00000000, observed 0x{pc:08X}"
    )
    dut.instr_data.value = program[pc]

    dut.rst.value = 0
    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"Expected PC 0x00000000 after reset release, observed 0x{pc:08X}"
    )

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"Expected PC 0x00000000 after falling edge, observed 0x{pc:08X}"
    )
