from collections.abc import Mapping

import cocotb
from cocotb.triggers import Timer

try:
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def raw_selectors_follow_funct3(dut):
    """md_op, rm and mem_funct3 each equal funct3 across the M group."""
    # (mnemonic, architectural funct3)
    cases = (
        ("mul", 0x0),
        ("mulh", 0x1),
        ("mulhsu", 0x2),
        ("mulhu", 0x3),
        ("div", 0x4),
        ("divu", 0x5),
        ("rem", 0x6),
        ("remu", 0x7),
    )

    # Register indices stay fixed and distinct; only the mnemonic varies.
    source = "\n".join(f"{mnemonic} x5, x10, x19" for mnemonic, _ in cases)
    program = assemble_rv32imfcb_zicond_zicsr(source)

    # An address-to-word mapping must yield its words, in address order.
    if isinstance(program, Mapping):
        words = [program[address] for address in sorted(program)]
    else:
        words = list(program)
    assert len(words) == len(cases), (
        f"assembler: expected {len(cases)} words, observed {len(words)}"
    )

    for (mnemonic, funct3), word in zip(cases, words):
        # R-type: funct7=0x01, rs2=x19, rs1=x10, rd=x5, opcode=0x33.
        expected_word = 0x033502B3 | (funct3 << 12)
        assert word == expected_word, (
            f"assembler {mnemonic}: expected 0x{expected_word:08X}, "
            f"observed 0x{word:08X}"
        )

        dut.instr.value = word & 0xFFFFFFFF
        await Timer(1, unit="ns")

        for name in ("md_op", "rm", "mem_funct3"):
            observed = int(getattr(dut, name).value)
            assert observed == funct3, (
                f"{mnemonic} instr=0x{word:08X}: {name} expected "
                f"0x{funct3:X}, observed 0x{observed:X}"
            )
