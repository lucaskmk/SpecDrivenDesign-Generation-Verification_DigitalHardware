import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_word_funct3_drives_word_width(dut):
    """Word-width selector funct3=0x2 (010) drives data_width=0x2 ("10").

    Only the public data_width output is asserted. The unit is purely
    combinational, so inputs are driven, the test waits for propagation with
    no clock, and then samples data_width. addr is at its lowest offset (0x0),
    and mem_read_word and store_data_in are fixed to distinct-byte values.
    """
    # Drive every input to a known value before the first read.
    dut.addr.value = 0x0                      # lowest offset
    dut.funct3.value = 0x2                    # word-width selector (010)
    dut.store_data_in.value = 0xDEADBEEF
    dut.mem_read_word.value = 0x3CA57F80      # bytes 0..3 = 0x80, 0x7F, 0xA5, 0x3C

    # Combinational propagation: no clock, no reset.
    await Timer(1, unit="ns")

    # data_width must equal funct3(1 downto 0) = 0x2 for funct3 = 0x2.
    observed = int(dut.data_width.value)
    expected = 0x2
    assert observed == expected, (
        f"funct3=0x2 addr=0x0 expected data_width=0x{expected:X}, "
        f"observed 0x{observed:X}"
    )
