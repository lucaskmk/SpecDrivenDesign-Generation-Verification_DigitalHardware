import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def signed_halfword_load_upper_offset(dut):
    """LH at byte offset 2 selects data_read_data[31:16] and sign-extends it."""
    dut.valid.value = 1
    dut.mem_read.value = 1
    dut.mem_write.value = 0
    dut.funct3.value = 0x1
    dut.addr.value = 0x89ABCDE2
    dut.store_data.value = 0xD4C3B2A1
    # Upper halfword 0x9672 has bit 15 set and bit 7 clear, so extending from
    # the wrong sign bit, the wrong lane or the wrong size all give other values.
    dut.data_read_data.value = 0x96725A3C

    await Timer(1, unit="ns")

    expected = 0xFFFF9672
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"LH offset 2: expected load_data=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
