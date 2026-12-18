import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_c_li_expands_to_addi_from_x0(dut):
    compressed_program = assemble_rv32imcb_zicond_zicsr("c.li x5, 7\n")
    expected_program = assemble_rv32imcb_zicond_zicsr("addi x5, x0, 7\n")

    compressed_word = next(iter(compressed_program.values()))
    expected_instr = next(iter(expected_program.values()))

    dut.instr_data.value = compressed_word
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (expected_instr, 1, 0)

    assert observed == expected, (
        f"Expected C.LI expansion (instr=0x{expected_instr:08X}, "
        f"is_compressed=1, illegal=0), observed "
        f"(instr=0x{observed[0]:08X}, is_compressed={observed[1]}, "
        f"illegal={observed[2]})"
    )
