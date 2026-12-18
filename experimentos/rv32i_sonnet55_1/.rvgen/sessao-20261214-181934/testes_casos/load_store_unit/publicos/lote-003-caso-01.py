import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_data_write_follows_mem_write(dut):
    """data_write must equal mem_write exactly, with no gating by other inputs."""
    # Drive every input to a non-trivial, legal value (no clock or reset on this entity).
    held_addr = 0x80001008          # aligned, bit 31 set
    held_store_data = 0xDEADBEEF
    held_funct3 = 0x2               # LW, canonical load funct3
    held_width_in = 0x2             # word
    held_read_data = 0x8C7D6E9F     # distinct from store_data

    dut.addr.value = held_addr
    dut.store_data.value = held_store_data
    dut.funct3.value = held_funct3
    dut.mem_write.value = 1
    dut.width_in.value = held_width_in
    dut.data_read_data.value = held_read_data

    # Store cycle: mem_write = 1, settle, sample.
    await Timer(1, unit="ns")
    observed_write_1 = int(dut.data_write.value)

    # Toggle only mem_write; every other input is held.
    dut.mem_write.value = 0
    await Timer(1, unit="ns")
    observed_write_0 = int(dut.data_write.value)

    # Confirm held inputs were indeed unchanged between the two samples.
    assert int(dut.addr.value) == held_addr, (
        f"addr changed: expected 0x{held_addr:08X}, observed 0x{int(dut.addr.value):08X}"
    )
    assert int(dut.store_data.value) == held_store_data, (
        f"store_data changed: expected 0x{held_store_data:08X}, "
        f"observed 0x{int(dut.store_data.value):08X}"
    )
    assert int(dut.funct3.value) == held_funct3, (
        f"funct3 changed: expected 0x{held_funct3:X}, observed 0x{int(dut.funct3.value):X}"
    )
    assert int(dut.width_in.value) == held_width_in, (
        f"width_in changed: expected 0x{held_width_in:X}, observed 0x{int(dut.width_in.value):X}"
    )
    assert int(dut.data_read_data.value) == held_read_data, (
        f"data_read_data changed: expected 0x{held_read_data:08X}, "
        f"observed 0x{int(dut.data_read_data.value):08X}"
    )

    assert observed_write_1 == 1, (
        f"data_write with mem_write=1: expected 1, observed {observed_write_1}"
    )
    assert observed_write_0 == 0, (
        f"data_write after toggling only mem_write to 0: expected 0, "
        f"observed {observed_write_0}"
    )
