import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_data_width_forwarding(dut):
    """data_width follows width_in exactly, independent of all other inputs."""
    # Held inputs: distinct non-trivial values that do not look like a width code.
    held_addr = 0x80000003
    held_store_data = 0xDEADBEEF
    held_funct3 = 0x5
    held_mem_write = 1
    held_read_data = 0x8C7D6E9F

    # Width codes: halfword first, then word.
    width_half = 0x1
    width_word = 0x2

    # Drive every input to a known value (no clock or reset on this entity).
    dut.addr.value = held_addr
    dut.store_data.value = held_store_data
    dut.funct3.value = held_funct3
    dut.mem_write.value = held_mem_write
    dut.data_read_data.value = held_read_data

    # First drive: halfword code.
    dut.width_in.value = width_half
    await Timer(1, unit="ns")
    observed_half = int(dut.data_width.value)
    assert observed_half == width_half, (
        f"data_width halfword mismatch: expected 0x{width_half:X}, "
        f"observed 0x{observed_half:X}"
    )

    # Second drive: change only width_in to the word code.
    dut.width_in.value = width_word
    await Timer(1, unit="ns")
    observed_word = int(dut.data_width.value)
    assert observed_word == width_word, (
        f"data_width word mismatch: expected 0x{width_word:X}, "
        f"observed 0x{observed_word:X}"
    )

    # The held inputs must be unchanged between the two observations.
    assert int(dut.addr.value) == held_addr, (
        f"addr changed: expected 0x{held_addr:08X}, "
        f"observed 0x{int(dut.addr.value):08X}"
    )
    assert int(dut.store_data.value) == held_store_data, (
        f"store_data changed: expected 0x{held_store_data:08X}, "
        f"observed 0x{int(dut.store_data.value):08X}"
    )
    assert int(dut.funct3.value) == held_funct3, (
        f"funct3 changed: expected 0x{held_funct3:X}, "
        f"observed 0x{int(dut.funct3.value):X}"
    )
    assert int(dut.mem_write.value) == held_mem_write, (
        f"mem_write changed: expected {held_mem_write}, "
        f"observed {int(dut.mem_write.value)}"
    )
    assert int(dut.data_read_data.value) == held_read_data, (
        f"data_read_data changed: expected 0x{held_read_data:08X}, "
        f"observed 0x{int(dut.data_read_data.value):08X}"
    )
