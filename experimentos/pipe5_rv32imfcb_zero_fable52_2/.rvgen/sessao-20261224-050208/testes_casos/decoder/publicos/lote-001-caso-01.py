import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_decoder_add_register_field_extraction(dut):
    """ADD x5, x9, x22: rd/rs1/rs2 match the operand registers and rs3 = instr[31:27]."""
    program = assemble_rv32imfcb_zicond_zicsr("add x5, x9, x22")
    assert len(program) == 1, (
        f"assembler word count mismatch: expected 0x1, observed 0x{len(program):X}"
    )
    first_pc = min(program)
    word = program[first_pc] & 0xFFFFFFFF

    # Operand register numbers of the assembly source above: mutually distinct
    # and non-zero, so a swapped field cannot pass.
    expected_rd = 0x05
    expected_rs1 = 0x09
    expected_rs2 = 0x16
    # Contract formula: rs3 is the raw copy of the top five bits of instr.
    expected_rs3 = (word >> 27) & 0x1F

    # Baseline: legal word, no upstream illegal, FS enabled, frm = RNE.
    dut.instr.value = word
    dut.c_illegal.value = 0
    dut.frm.value = 0x0
    dut.fs_off.value = 0

    await Timer(1, unit="ns")

    observed_rd = int(dut.rd.value)
    observed_rs1 = int(dut.rs1.value)
    observed_rs2 = int(dut.rs2.value)
    observed_rs3 = int(dut.rs3.value)

    assert observed_rd == expected_rd, (
        f"rd mismatch for ADD x5,x9,x22 (instr=0x{word:08X}): "
        f"expected 0x{expected_rd:02X}, observed 0x{observed_rd:02X}"
    )
    assert observed_rs1 == expected_rs1, (
        f"rs1 mismatch for ADD x5,x9,x22 (instr=0x{word:08X}): "
        f"expected 0x{expected_rs1:02X}, observed 0x{observed_rs1:02X}"
    )
    assert observed_rs2 == expected_rs2, (
        f"rs2 mismatch for ADD x5,x9,x22 (instr=0x{word:08X}): "
        f"expected 0x{expected_rs2:02X}, observed 0x{observed_rs2:02X}"
    )
    assert observed_rs3 == expected_rs3, (
        f"rs3 mismatch for ADD x5,x9,x22 (instr=0x{word:08X}): "
        f"expected 0x{expected_rs3:02X}, observed 0x{observed_rs3:02X}"
    )
