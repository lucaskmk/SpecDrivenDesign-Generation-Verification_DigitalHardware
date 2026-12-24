import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def assemble_single_word(source):
    """Assemble one 32-bit instruction and return its encoding as an integer."""
    program = assemble_rv32imfcb_zicond_zicsr(source)
    if isinstance(program, (bytes, bytearray)):
        assert len(program) == 4, (
            f"'{source}': expected 4 bytes, observed {len(program)}"
        )
        return int.from_bytes(program, "little")

    if isinstance(program, dict):
        words = [program[address] for address in sorted(program)]
    else:
        words = list(program)
    assert len(words) == 1, (
        f"'{source}': expected 1 instruction word, observed {len(words)}"
    )
    return int(words[0]) & 0xFFFFFFFF


@cocotb.test()
async def instruction_class_selects_alu_operand_a_source(dut):
    """LUI, AUIPC and ADDI must select zero, pc and rs1 as ALU operand A."""
    # (assembly source, expected op_a_sel, operand A source name)
    cases = (
        ("lui x5, 0x12345", 0x2, "zero"),
        ("auipc x5, 0x12345", 0x1, "pc"),
        ("addi x5, x6, 1", 0x0, "rs1"),
    )
    encoded_cases = [
        (source, assemble_single_word(source), expected, source_name)
        for source, expected, source_name in cases
    ]

    # Held constant so that only the instruction changes between checks.
    dut.illegal_c.value = 0
    dut.frm.value = 0x0
    dut.fs.value = 0x1

    for source, word, expected, source_name in encoded_cases:
        dut.instr.value = word
        await Timer(1, unit="ns")

        # Support only: confirm that the stimulus was accepted as legal.
        illegal = int(dut.illegal.value)
        assert illegal == 0, (
            f"'{source}' instr=0x{word:08X}: expected illegal=0, "
            f"observed illegal={illegal}"
        )

        # Focal check: the instruction determines the operand A source.
        observed = int(dut.op_a_sel.value)
        assert observed == expected, (
            f"'{source}' instr=0x{word:08X}: expected op_a_sel=0x{expected:X} "
            f"({source_name}), observed op_a_sel=0x{observed:X}"
        )
