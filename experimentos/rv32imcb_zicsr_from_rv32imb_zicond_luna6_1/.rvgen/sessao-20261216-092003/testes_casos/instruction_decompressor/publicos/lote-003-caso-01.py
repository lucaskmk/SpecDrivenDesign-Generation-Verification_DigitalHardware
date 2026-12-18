import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_c_addi_expands_with_destination_as_first_source(dut):
    compressed_program = assemble_rv32imcb_zicond_zicsr("c.addi x9, 5")
    expected_program = assemble_rv32imcb_zicond_zicsr("addi x9, x9, 5")

    compressed_word = next(iter(compressed_program.values()))
    expected_instruction = next(iter(expected_program.values()))

    dut.instr_data.value = compressed_word
    await Timer(1, unit="ns")

    observed_instruction = int(dut.instr.value)
    observed_compressed = int(dut.is_compressed.value)
    observed_illegal = int(dut.illegal.value)

    assert observed_instruction == expected_instruction, (
        f"Expected ADDI expansion {expected_instruction:#010x}, "
        f"observed {observed_instruction:#010x}"
    )
    assert observed_compressed == 1, (
        f"Expected is_compressed=1, observed {observed_compressed}"
    )
    assert observed_illegal == 0, f"Expected illegal=0, observed {observed_illegal}"
