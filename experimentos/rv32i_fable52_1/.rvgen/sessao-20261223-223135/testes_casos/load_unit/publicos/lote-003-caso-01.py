import cocotb
from cocotb.triggers import Timer


REFERENCE_WORD_A = 0x8A7B9C5D

MEM_WIDTH_BYTE = 0x0
MEM_WIDTH_WORD = 0x2

ADDR_LOW_OFFSET_ZERO = 0x0
LOAD_SIGNED = 0


@cocotb.test()
async def test_load_unit_word_pass_through(dut):
    """Word width (mem_width = 0x2) passes data_read_data through unchanged."""
    # Support: baseline byte-width configuration with every input driven to a
    # known value (the entity is purely combinational: no clk, no rst).
    dut.data_read_data.value = REFERENCE_WORD_A
    dut.addr_low.value = ADDR_LOW_OFFSET_ZERO
    dut.mem_width.value = MEM_WIDTH_BYTE
    dut.load_unsigned.value = LOAD_SIGNED

    # Wait for combinational settling.
    await Timer(1, unit="ns")

    baseline_value = dut.load_data.value
    assert baseline_value.is_resolvable, (
        f"load_data is not fully resolved in the baseline byte configuration "
        f"(data_read_data=0x{REFERENCE_WORD_A:08X}, addr_low=0x0, "
        f"mem_width=0x0, load_unsigned=0): observed {baseline_value}"
    )
    baseline = int(baseline_value)

    # Focal: change only mem_width to the word encoding. data_read_data,
    # addr_low and load_unsigned are left untouched.
    dut.mem_width.value = MEM_WIDTH_WORD

    # Wait for combinational settling.
    await Timer(1, unit="ns")

    word_value = dut.load_data.value
    assert word_value.is_resolvable, (
        f"load_data is not fully resolved in the word configuration "
        f"(data_read_data=0x{REFERENCE_WORD_A:08X}, addr_low=0x0, "
        f"mem_width=0x2, load_unsigned=0): observed {word_value}"
    )
    observed = int(word_value)

    expected = REFERENCE_WORD_A
    assert observed == expected, (
        f"load_data mismatch for word access with "
        f"data_read_data=0x{REFERENCE_WORD_A:08X}, addr_low=0x0, "
        f"mem_width=0x2, load_unsigned=0: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

    # The full 32-bit output must differ from the baseline byte-width sample,
    # showing that mem_width alone caused the change.
    assert observed != baseline, (
        f"load_data did not change when only mem_width went from 0x0 to 0x2 "
        f"with data_read_data=0x{REFERENCE_WORD_A:08X}, addr_low=0x0, "
        f"load_unsigned=0: expected a value different from the baseline "
        f"0x{baseline:08X}, observed 0x{observed:08X}"
    )
