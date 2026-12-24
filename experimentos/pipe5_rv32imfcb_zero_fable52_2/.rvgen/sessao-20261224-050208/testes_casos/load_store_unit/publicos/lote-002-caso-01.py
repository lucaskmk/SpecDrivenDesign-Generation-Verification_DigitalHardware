import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lbu_zero_extends_selected_byte(dut):
    """LBU (funct3 = 0x4) at addr offset 0x1 zero-extends read_data byte 1."""
    read_word = 0x11228044  # distinct bytes; only byte lane 1 has its MSB set
    byte_lane = 0x1

    dut.funct3.value = 0x4
    dut.addr.value = 0x00000001
    dut.mem_read.value = 1
    dut.mem_write.value = 0
    dut.store_data_in.value = 0x00000000
    dut.read_data.value = read_word

    await Timer(1, unit="ns")

    selected_byte = (read_word >> (8 * byte_lane)) & 0xFF
    expected = selected_byte  # zero-extended: 0x00000080

    value = dut.load_data.value
    assert value.is_resolvable, (
        f"load_data has undefined bits for LBU at addr offset 0x1 with "
        f"read_data 0x{read_word:08X}: expected 0x{expected:08X}, observed {value}"
    )
    observed = int(value)

    assert observed == expected, (
        f"load_data mismatch for LBU at addr offset 0x1 with read_data "
        f"0x{read_word:08X}: expected 0x{expected:08X}, observed 0x{observed:08X} "
        f"(low byte expected 0x{selected_byte:02X}, observed 0x{observed & 0xFF:02X}; "
        f"upper 24 bits expected 0x000000, observed 0x{(observed >> 8) & 0xFFFFFF:06X})"
    )
