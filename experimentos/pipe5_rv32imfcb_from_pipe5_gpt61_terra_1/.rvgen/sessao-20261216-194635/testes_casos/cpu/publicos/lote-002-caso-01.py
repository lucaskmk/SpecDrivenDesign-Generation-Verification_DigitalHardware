import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_reset_deassertion_does_not_advance_pc(dut):
    program = assemble_rv32imb_zicond("""
        addi x0, x0, 0
    """)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    # The first rising edge occurs well after both observations.
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"Expected reset PC 0x00000000, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"Expected PC 0x00000000 after reset deassertion before a rising edge, "
        f"observed 0x{observed:08X}"
    )
