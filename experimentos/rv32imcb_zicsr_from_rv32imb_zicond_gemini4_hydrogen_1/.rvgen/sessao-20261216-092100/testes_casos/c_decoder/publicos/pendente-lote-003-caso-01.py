import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_decoder_upper_halfword_independence(dut):
    """Verify instr_raw(31 downto 16) is ignored when instr_raw(1 downto 0) selects 16-bit decoding."""
    compressed_cases = (
        ("c.addi x10, 1", 0x00000505, 0x00150513),
        ("c.sub x8, x9", 0x00008C05, 0x40940433),
        ("c.xor x10, x11", 0x00008D2D, 0x00B54533),
        ("c.or x12, x13", 0x00008E55, 0x00D66633),
        ("c.and x14, x15", 0x00008F7D, 0x00F77733),
    )

    trailing_instructions = (
        ("c.and x15, x14", 0x00008FF9),
        ("c.xor x13, x12", 0x00008EB1),
        ("andi x31, x31, -1", 0xFFFFFF93),
        ("lui x21, 0x5AA5A", 0x5AA5AAB7),
    )

    for ci_asm, ci_word, expected_instr_32 in compressed_cases:
        base_word = ci_word & 0xFFFFFFFF
        assert (base_word & 0x0000FFFF) != 0x0000, (
            f"Expected nonzero compressed halfword for {ci_asm!r}, got instr_raw=0x{base_word:08X}"
        )
        assert (base_word & 0xFFFF0000) == 0x00000000, (
            f"Expected zero upper halfword for {ci_asm!r}, got instr_raw=0x{base_word:08X}"
        )
        assert (base_word & 0x3) != 0x3, (
            f"Expected compressed low bits for {ci_asm!r}, got instr_raw=0x{base_word:08X}"
        )

        dut.instr_raw.value = base_word
        await Timer(1, unit="ns")

        base_instr_32 = int(dut.instr_32.value)
        base_is_compressed = int(dut.is_compressed.value)
        base_c_illegal = int(dut.c_illegal.value)

        assert (base_instr_32, base_is_compressed, base_c_illegal) == (expected_instr_32, 1, 0), (
            f"Zero-upper-halfword baseline mismatch for {ci_asm!r} (instr_raw=0x{base_word:08X}): "
            f"expected (instr_32=0x{expected_instr_32:08X}, is_compressed=1, c_illegal=0), "
            f"got (instr_32=0x{base_instr_32:08X}, is_compressed={base_is_compressed}, c_illegal={base_c_illegal})"
        )

        for trailing_asm, trailing_word in trailing_instructions:
            combined_word = (((trailing_word & 0x0000FFFF) << 16) | (base_word & 0x0000FFFF)) & 0xFFFFFFFF
            assert (combined_word & 0x0000FFFF) == (base_word & 0x0000FFFF), (
                f"Lower halfword changed when trailing {trailing_asm!r} was appended to {ci_asm!r}: "
                f"expected 0x{base_word & 0x0000FFFF:04X}, got 0x{combined_word & 0x0000FFFF:04X}"
            )
            assert (combined_word & 0xFFFF0000) != 0x00000000, (
                f"Expected nonzero upper halfword from trailing {trailing_asm!r}, got instr_raw=0x{combined_word:08X}"
            )

            dut.instr_raw.value = combined_word
            await Timer(1, unit="ns")

            obs_instr_32 = int(dut.instr_32.value)
            obs_is_compressed = int(dut.is_compressed.value)
            obs_c_illegal = int(dut.c_illegal.value)

            assert (obs_instr_32, obs_is_compressed, obs_c_illegal) == (base_instr_32, 1, 0), (
                f"Upper halfword affected compressed decoding for {ci_asm!r} with trailing {trailing_asm!r} "
                f"(instr_raw=0x{combined_word:08X}): "
                f"expected (instr_32=0x{base_instr_32:08X}, is_compressed=1, c_illegal=0), "
                f"got (instr_32=0x{obs_instr_32:08X}, is_compressed={obs_is_compressed}, c_illegal={obs_c_illegal})"
            )
