import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def halfword_store_upper_offset_low_bit_packing(dut):
    """SH at byte offset 2 drives zext32(store_data[15:0]) in the low bits."""
    dut.valid.value = 1
    dut.mem_read.value = 0
    dut.mem_write.value = 1
    dut.funct3.value = 0x1
    dut.addr.value = 0x89ABCDE2
    dut.store_data.value = 0xD4C3B2A1
    dut.data_read_data.value = 0x8493A657

    await Timer(1, unit="ns")

    # Support evidence only: the observed data belongs to an accepted store.
    observed_write = int(dut.data_write.value)
    assert observed_write == 1, (
        f"SH offset 2: expected data_write=1, observed {observed_write}"
    )

    expected = 0x0000B2A1
    observed = int(dut.data_write_data.value)
    assert observed == expected, (
        f"SH offset 2: expected data_write_data=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
