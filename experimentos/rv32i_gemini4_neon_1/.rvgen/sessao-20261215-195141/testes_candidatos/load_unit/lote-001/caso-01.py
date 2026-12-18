import cocotb
from cocotb.triggers import Timer

FUNCT3_LW = 0x2


@cocotb.test()
async def test_load_unit_lw_passthrough(dut):
    """Verify LW passes all 32 bits of mem_data unchanged across offsets and word boundaries."""
    fixed_word = 0xDEADBEEF

    # Drive all input ports before first observation; hold funct3 and mem_data constant
    # while varying addr_offset across all four two-bit offsets.
    dut.funct3.value = FUNCT3_LW
    dut.mem_data.value = fixed_word
    for offset in (0x0, 0x1, 0x2, 0x3):
        dut.addr_offset.value = offset
        await Timer(1, unit="ns")

        observed = int(dut.load_data.value)
        assert observed == fixed_word, (
            f"LW passthrough mismatch at funct3=0x{FUNCT3_LW:X}, "
            f"addr_offset=0x{offset:X}, mem_data=0x{fixed_word:08X}: "
            f"expected 0x{fixed_word:08X}, got 0x{observed:08X}"
        )

    # Hold funct3 at LW and addr_offset at aligned 0x0 while varying mem_data
    # across both top-bit polarities and extreme 32-bit word boundaries.
    word_patterns = (
        0x12345678,  # distinct non-zero bytes, top bit clear
        0xDEADBEEF,  # distinct non-zero bytes, top bit set
        0x00000000,  # all-zero boundary
        0x7FFFFFFF,  # maximum signed positive boundary
        0x80000000,  # minimum signed negative boundary
        0xFFFFFFFF,  # all-ones boundary
    )
    aligned_offset = 0x0
    dut.addr_offset.value = aligned_offset
    for word in word_patterns:
        dut.mem_data.value = word
        await Timer(1, unit="ns")

        observed = int(dut.load_data.value)
        assert observed == word, (
            f"LW word boundary mismatch at funct3=0x{FUNCT3_LW:X}, "
            f"addr_offset=0x{aligned_offset:X}, mem_data=0x{word:08X}: "
            f"expected 0x{word:08X}, got 0x{observed:08X}"
        )
