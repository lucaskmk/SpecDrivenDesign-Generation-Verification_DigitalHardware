import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_reserved_funct3_zero_output(dut):
    """Verify reserved funct3 encodings clamp load_data to 0x00000000 across all addr_offset values."""
    mem_word = 0xF172C345
    lw_funct3 = 0x2
    reserved_funct3_values = (0x3, 0x6, 0x7)
    addr_offsets = (0x0, 0x1, 0x2, 0x3)

    # Support baseline: drive a valid full-word load on a non-zero word with distinct mixed-sign bytes.
    dut.mem_data.value = mem_word
    dut.addr_offset.value = 0x0
    dut.funct3.value = lw_funct3
    await Timer(1, unit="ns")

    baseline_observed = int(dut.load_data.value)
    assert baseline_observed == mem_word, (
        f"LW support baseline mismatch for mem_data=0x{mem_word:08X}, "
        f"addr_offset=0x0, funct3=0x{lw_funct3:X}: "
        f"expected 0x{mem_word:08X}, got 0x{baseline_observed:08X}"
    )

    # Verify every reserved funct3 clears load_data to 0x00000000 across all addr_offset values.
    expected_zero = 0x00000000
    for funct3 in reserved_funct3_values:
        dut.funct3.value = funct3
        for offset in addr_offsets:
            dut.addr_offset.value = offset
            await Timer(1, unit="ns")

            observed = int(dut.load_data.value)
            assert observed == expected_zero, (
                f"Reserved funct3=0x{funct3:X} with mem_data=0x{mem_word:08X}, "
                f"addr_offset=0x{offset:X} did not drive zero: "
                f"expected 0x{expected_zero:08X}, got 0x{observed:08X}"
            )
