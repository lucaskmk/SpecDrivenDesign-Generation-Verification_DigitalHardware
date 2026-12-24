import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def first_word(program):
    """Return the first 32-bit instruction word of an assembled program."""
    if isinstance(program, (bytes, bytearray)):
        return int.from_bytes(program[:4], "little")
    if isinstance(program, dict):
        return int(program[min(program)])
    return int(program[0])


@cocotb.test()
async def uncompressed_addi_passes_through(dut):
    """A 32-bit ADDI is classified as uncompressed and is not modified."""
    word = first_word(assemble_rv32imfcb_zicond_zicsr("addi x10, x11, 1445\n"))

    # Stimulus sanity: confirm the intended 32-bit instruction was assembled.
    fields = {
        "opcode": (word & 0x7F, 0x13),
        "rd": ((word >> 7) & 0x1F, 10),
        "funct3": ((word >> 12) & 0x7, 0x0),
        "rs1": ((word >> 15) & 0x1F, 11),
        "imm": (word >> 20, 1445),
    }
    for name, (actual, wanted) in fields.items():
        assert actual == wanted, (
            f"bad stimulus 0x{word:08X}: field {name} "
            f"expected 0x{wanted:X}, observed 0x{actual:X}"
        )

    dut.instr_in.value = word
    await Timer(1, unit="ns")

    observed = dut.is_compressed.value
    assert observed == 0, (
        f"is_compressed for instr_in=0x{word:08X}: "
        f"expected 0, observed {observed}"
    )

    observed = dut.instr_out.value
    assert observed == word, (
        f"instr_out for instr_in=0x{word:08X}: "
        f"expected 0x{word:08X}, observed {observed}"
    )

    observed = dut.raw_instr.value
    assert observed == word, (
        f"raw_instr for instr_in=0x{word:08X}: "
        f"expected 0x{word:08X}, observed {observed}"
    )

    # This only means "not an illegal 16-bit encoding"; the legality of
    # 32-bit words is judged by the instruction decoder.
    observed = dut.illegal_c.value
    assert observed == 0, (
        f"illegal_c for instr_in=0x{word:08X}: "
        f"expected 0, observed {observed}"
    )
