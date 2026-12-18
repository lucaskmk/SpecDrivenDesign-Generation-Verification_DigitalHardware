import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_c_decoder_32bit_passthrough(dut):
    """Verify length detection and bit-exact 32-bit pass-through for standard RV32I instructions."""
    asm_source = """
loop_entry:
    lui x5, 0x5A5A5
    auipc x6, 0x3C3C3
    xori x12, x25, -683
    lw x14, -4(x2)
    sw x27, -16(x2)
    sub x15, x31, x29
    bne x28, x29, loop_entry
    jal x1, loop_entry
"""
    mnemonics = [
        "lui x5, 0x5A5A5",
        "auipc x6, 0x3C3C3",
        "xori x12, x25, -683",
        "lw x14, -4(x2)",
        "sw x27, -16(x2)",
        "sub x15, x31, x29",
        "bne x28, x29, loop_entry",
        "jal x1, loop_entry",
    ]

    rom = assemble_rv32imcb_zicond_zicsr(asm_source)
    assert len(rom) == 2 * len(mnemonics), (
        f"Expected {2 * len(mnemonics)} halfword-indexed ROM entries, got {len(rom)}"
    )

    words = [rom[idx * 4] & 0xFFFFFFFF for idx in range(len(mnemonics)) if (idx * 4) in rom]
    assert len(words) == len(mnemonics), (
        f"Expected {len(mnemonics)} assembled instructions, got {len(words)}"
    )

    for label, word in zip(mnemonics, words):
        assert (word & 0x3) == 0x3, (
            f"Expected 32-bit RV32I instruction for '{label}', got 0x{word:08X}"
        )
        assert (word >> 16) != 0x0000, (
            f"Expected nonzero upper halfword for '{label}', got 0x{word:08X}"
        )

        dut.instr_raw.value = word
        await Timer(1, unit="ns")

        observed_instr = int(dut.instr_32.value)
        observed_comp = int(dut.is_compressed.value)
        observed_illegal = int(dut.c_illegal.value)

        assert observed_comp == 0, (
            f"For '{label}' (0x{word:08X}): expected is_compressed=0, got {observed_comp}"
        )
        assert observed_illegal == 0, (
            f"For '{label}' (0x{word:08X}): expected c_illegal=0, got {observed_illegal}"
        )
        assert observed_instr == word, (
            f"For '{label}' (0x{word:08X}): expected instr_32=0x{word:08X}, "
            f"got 0x{observed_instr:08X}"
        )
