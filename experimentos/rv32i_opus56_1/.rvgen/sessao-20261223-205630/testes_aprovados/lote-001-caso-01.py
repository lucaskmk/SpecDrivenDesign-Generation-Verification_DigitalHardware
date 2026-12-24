import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_rising_edge_advances_pc_to_pc_plus_4(dut):
    """One rising edge outside reset moves instr_addr from pc to pc + 4."""
    reset_pc = 0x00000000
    next_pc = 0x00000004

    program = assemble_rv32i("addi x0, x0, 0")
    instruction = program[reset_pc]

    # Drive every input to a known value and assert reset with the clock low.
    dut.clk.value = 0
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(5, unit="ns")

    # Release reset while clk stays low, away from any rising edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Precondition: without a rising edge, the PC is still the reset address.
    observed = dut.instr_addr.value
    assert observed == reset_pc, (
        f"instr_addr after reset release, before the rising edge "
        f"(instr_data=0x{instruction:08X}): "
        f"expected 0x{reset_pc:08X}, observed {observed}"
    )

    # Apply exactly one rising edge while the same instruction is held.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = dut.instr_addr.value
    assert observed == next_pc, (
        f"instr_addr after one rising edge from PC 0x{reset_pc:08X} "
        f"(instr_data=0x{instruction:08X}): "
        f"expected 0x{next_pc:08X}, observed {observed}"
    )
