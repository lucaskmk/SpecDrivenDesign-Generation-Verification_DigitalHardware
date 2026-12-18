import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_signed_halfword_lane_and_sign_extend(dut):
    """Verify LH aligned halfword lane selection and sign extension from bit 15."""
    mem_word = 0x81726394

    dut.data_width.value = 0x1
    dut.load_unsigned.value = 0
    dut.mem_read_data.value = mem_word

    # Lower aligned halfword (0x6394): halfword MSB is 0, low-byte MSB is 1
    dut.addr_low.value = 0x0
    await Timer(1, unit="ns")
    expected_lower = 0x00006394
    observed_lower = int(dut.load_data.value)
    assert observed_lower == expected_lower, (
        f"load_data mismatch for LH at addr_low=0x0 with mem_read_data=0x{mem_word:08X}: "
        f"expected 0x{expected_lower:08X}, got 0x{observed_lower:08X}"
    )

    # Upper aligned halfword (0x8172): halfword MSB is 1, low-byte MSB is 0
    dut.addr_low.value = 0x2
    await Timer(1, unit="ns")
    expected_upper = 0xFFFF8172
    observed_upper = int(dut.load_data.value)
    assert observed_upper == expected_upper, (
        f"load_data mismatch for LH at addr_low=0x2 with mem_read_data=0x{mem_word:08X}: "
        f"expected 0x{expected_upper:08X}, got 0x{observed_upper:08X}"
    )
