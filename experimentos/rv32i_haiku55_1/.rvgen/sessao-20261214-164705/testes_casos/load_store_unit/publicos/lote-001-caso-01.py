import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_sb_zero_fills_upper_store_bits(dut):
    """SB (funct3=0x0) with nonzero upper bits in store_data_in: store_data_out
    must be the low byte 0xE7 zero-extended, i.e. 0x000000E7 with bits 31:8 = 0x000000."""

    # Drive every input to a known value before the first read.
    # Store-byte selector, fixed address, fixed control value on mem_read_word.
    dut.addr.value = 0x2
    dut.funct3.value = 0x0                    # SB selector
    dut.mem_read_word.value = 0x3CA57F80     # fixed control value, not used by the store path
    # Low byte 0xE7 is nonzero; upper 24 bits 0x5A3C91 are nonzero and not a sign pattern.
    dut.store_data_in.value = 0x5A3C91E7

    # Purely combinational unit: no clock, no reset. Let the outputs settle.
    await Timer(1, unit="ns")

    observed = int(dut.store_data_out.value)
    # Expected: low byte 0xE7 in bits 7:0, bits 31:8 forced to zero.
    expected = 0x000000E7
    assert observed == expected, (
        f"SB store_data_in=0x5A3C91E7 expected store_data_out=0x{expected:08X} "
        f"(low byte 0xE7 zero-extended, upper bits 31:8 = 0x000000), "
        f"observed 0x{observed:08X}"
    )
