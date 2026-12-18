import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_reset_suppresses_data_write_without_clock_edge(dut):
    program = assemble_rv32imb_zicond("""
        addi x0, x0, 0
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = program.get(pc, program[0x00000000])
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 0, (
        f"Expected data_write 0 during reset, observed {observed}"
    )
