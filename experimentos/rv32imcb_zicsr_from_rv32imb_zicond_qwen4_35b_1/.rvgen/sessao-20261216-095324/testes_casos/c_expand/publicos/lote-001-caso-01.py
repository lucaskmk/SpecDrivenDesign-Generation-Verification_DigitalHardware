import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_nop_length_classification(dut):
    # Focal behavior: 16-bit fetch length classification (is_compr = 1).
    #
    # Stimulus: drive a compressed NOP hint (C.NOP, ci = 0x0001) with a
    # non-zero upper half so the driven word is not all zeros.
    # C.NOP encoding: quadrant 1 (ci[1:0] = 01), funct3 = 000, rd = x0, imm = 0.
    # This is a legal HINT; the canonical 32-bit expansion is
    # addi x0, x0, 0 = 0x00000013.
    #
    # Expected observations:
    #   is_compr = 1          (16-bit fetch class, complement of 32-bit pass-through)
    #   illegal   = 0          (legal compressed encoding)
    #   instr32   = 0x00000013 (canonical expansion, differs from raw fetch)
    #
    # The block is purely combinational: no clock, no reset.
    # Only the four declared public ports are used.

    # Compressed NOP: ci = 0x0001, upper half = 0xDEAD (non-zero pattern,
    # ignored by c_expand when is_compr = 1; not varied here per the plan).
    fetch_word = 0xDEAD0001
    dut.instr_fetch.value = fetch_word

    # Wait for combinational settling (no clock or reset required).
    await Timer(1, unit="ns")

    # Sample the three outputs once.
    observed_is_compr = int(dut.is_compr.value)
    observed_illegal = int(dut.illegal.value)
    observed_instr32 = int(dut.instr32.value)

    # 1. is_compr must be 1 for a 16-bit fetch (instr_fetch(1:0) = 01 != 11).
    assert observed_is_compr == 1, (
        f"expected is_compr = 1 for 16-bit fetch (instr_fetch(1:0) = 0x1); "
        f"observed is_compr = {observed_is_compr}"
    )

    # 2. illegal must be 0 for a legal compressed encoding (C.NOP HINT).
    assert observed_illegal == 0, (
        f"expected illegal = 0 for legal compressed NOP hint; "
        f"observed illegal = {observed_illegal}"
    )

    # 3. instr32 must be the canonical 32-bit expansion of C.NOP:
    #    addi x0, x0, 0 = 0x00000013.
    expected_instr32 = 0x00000013
    assert observed_instr32 == expected_instr32, (
        f"expected instr32 = 0x{expected_instr32:08x} "
        f"(canonical expansion of C.NOP); "
        f"observed instr32 = 0x{observed_instr32:08x}"
    )

    # 4. instr32 must differ from the raw fetch word, proving the
    #    compressed decompression path was taken rather than pass-through.
    assert observed_instr32 != fetch_word, (
        f"instr32 (0x{observed_instr32:08x}) must differ from raw fetch "
        f"(0x{fetch_word:08x}) to prove the decompression path was taken "
        f"rather than 32-bit pass-through"
    )
