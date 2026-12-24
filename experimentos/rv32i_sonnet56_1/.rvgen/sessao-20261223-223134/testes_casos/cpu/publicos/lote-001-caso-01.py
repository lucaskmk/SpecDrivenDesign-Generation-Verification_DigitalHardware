import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


RESET_PC = 0x00000000
NEXT_PC = 0x00000004


@cocotb.test()
async def test_sequential_instruction_advances_fetch_address_by_four(dut):
    """A non-control-transfer instruction advances instr_addr to the next word."""
    program = assemble_rv32i("addi x0, x0, 0")

    # Drive every input to a known value and apply an asynchronous reset pulse.
    dut.clk.value = 0
    dut.instr_data.value = program[RESET_PC]
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == RESET_PC, (
        f"instr_addr during reset: expected 0x{RESET_PC:08X}, got 0x{observed:08X}"
    )

    # Release reset with the clock low: no instruction has completed yet.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == RESET_PC, (
        "instr_addr after reset release, before any rising edge: "
        f"expected 0x{RESET_PC:08X}, got 0x{observed:08X}"
    )
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"data_write before the edge of addi x0, x0, 0: expected 0, got {observed_write}"
    )

    # Complete exactly one instruction.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == NEXT_PC, (
        f"instr_addr after completing addi x0, x0, 0 at PC 0x{RESET_PC:08X}: "
        f"expected 0x{NEXT_PC:08X}, got 0x{observed:08X}"
    )
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"data_write after the edge of addi x0, x0, 0: expected 0, got {observed_write}"
    )

    dut.clk.value = 0
    await Timer(1, unit="ns")
