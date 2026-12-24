import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_store_asserts_data_write_outside_reset(dut):
    """Outside reset, a store drives data_write to 1; a non-store leaves it at 0."""
    non_store_program = assemble_rv32i("addi x0, x0, 0")
    store_program = assemble_rv32i("sw x0, 0(x0)")
    reset_pc = 0x00000000

    # Drive every input to a known value. clk stays low for the whole test,
    # so no rising edge occurs and no instruction completes.
    dut.clk.value = 0
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = non_store_program[reset_pc]
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release reset with the clock low: the PC remains at the reset address.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_pc = dut.instr_addr.value
    assert observed_pc == reset_pc, (
        f"instr_addr after reset release: expected 0x{reset_pc:08X}, "
        f"observed {observed_pc}"
    )

    # Baseline: a non-store instruction outside reset does not request a write.
    baseline_word = non_store_program[int(observed_pc)]
    dut.instr_data.value = baseline_word
    await Timer(1, unit="ns")

    observed_write = dut.data_write.value
    assert observed_write == 0, (
        f"data_write for ADDI x0, x0, 0 (instr_data=0x{baseline_word:08X}, "
        f"PC=0x{reset_pc:08X}, rst=0): expected 0, observed {observed_write}"
    )

    # Replace only the instruction, at the same PC and without a clock edge.
    store_word = store_program[int(observed_pc)]
    dut.instr_data.value = store_word
    await Timer(1, unit="ns")

    observed_write = dut.data_write.value
    assert observed_write == 1, (
        f"data_write for SW x0, 0(x0) (instr_data=0x{store_word:08X}, "
        f"PC=0x{reset_pc:08X}, rst=0): expected 1, observed {observed_write}"
    )
