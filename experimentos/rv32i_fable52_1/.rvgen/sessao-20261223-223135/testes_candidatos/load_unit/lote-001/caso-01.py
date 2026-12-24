import cocotb
from cocotb.triggers import Timer


# Reference word A from the load_unit contract: byte lanes 0..3 are
# 0x5D, 0x9C, 0x7B, 0x8A. Lane 1 (0x9C) has its most significant bit set.
REFERENCE_WORD_A = 0x8A7B9C5D
ADDR_LOW_LANE_1 = 0x1
MEM_WIDTH_BYTE = 0x0


async def drive_and_sample(dut, data_read_data, addr_low, mem_width, load_unsigned):
    """Drive all four inputs, wait for combinational settling, return load_data."""
    dut.data_read_data.value = data_read_data & 0xFFFFFFFF
    dut.addr_low.value = addr_low & 0x3
    dut.mem_width.value = mem_width & 0x3
    dut.load_unsigned.value = load_unsigned & 0x1
    await Timer(1, unit="ns")
    return int(dut.load_data.value)


@cocotb.test()
async def test_load_unit_byte_zero_extension_negative_byte(dut):
    """LBU of byte lane 1 of 0x8A7B9C5D zero-extends to 0x0000009C."""
    # The entity is purely combinational: it has no clk and no rst ports.

    # Support (not separate coverage): the already-witnessed signed
    # configuration, so that the only difference from the focal stimulus is
    # load_unsigned.
    signed_expected = 0xFFFFFF9C
    signed_observed = await drive_and_sample(
        dut,
        data_read_data=REFERENCE_WORD_A,
        addr_low=ADDR_LOW_LANE_1,
        mem_width=MEM_WIDTH_BYTE,
        load_unsigned=0,
    )
    assert signed_observed == signed_expected, (
        f"support load_data mismatch for data_read_data=0x{REFERENCE_WORD_A:08X}, "
        f"addr_low=0x{ADDR_LOW_LANE_1:X}, mem_width=0x{MEM_WIDTH_BYTE:X}, "
        f"load_unsigned=0: expected 0x{signed_expected:08X}, "
        f"observed 0x{signed_observed:08X}"
    )

    # Focal stimulus: same word, same lane, same width; only load_unsigned
    # changes to the zero-extension mode.
    unsigned_expected = 0x0000009C
    unsigned_observed = await drive_and_sample(
        dut,
        data_read_data=REFERENCE_WORD_A,
        addr_low=ADDR_LOW_LANE_1,
        mem_width=MEM_WIDTH_BYTE,
        load_unsigned=1,
    )
    assert unsigned_observed == unsigned_expected, (
        f"load_data mismatch for data_read_data=0x{REFERENCE_WORD_A:08X}, "
        f"addr_low=0x{ADDR_LOW_LANE_1:X}, mem_width=0x{MEM_WIDTH_BYTE:X}, "
        f"load_unsigned=1: expected 0x{unsigned_expected:08X}, "
        f"observed 0x{unsigned_observed:08X}"
    )

    # Toggling only load_unsigned must change only bits 31:8 (full 32-bit
    # comparison of the difference between the two results).
    difference_expected = 0xFFFFFF00
    difference_observed = signed_observed ^ unsigned_observed
    assert difference_observed == difference_expected, (
        f"signed/unsigned load_data difference mismatch for "
        f"data_read_data=0x{REFERENCE_WORD_A:08X}, addr_low=0x{ADDR_LOW_LANE_1:X}, "
        f"mem_width=0x{MEM_WIDTH_BYTE:X}: expected 0x{difference_expected:08X}, "
        f"observed 0x{difference_observed:08X} "
        f"(signed 0x{signed_observed:08X}, unsigned 0x{unsigned_observed:08X})"
    )
