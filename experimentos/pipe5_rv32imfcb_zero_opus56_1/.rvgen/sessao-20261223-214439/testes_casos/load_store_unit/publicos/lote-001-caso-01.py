import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def unsigned_byte_load_zero_extends(dut):
    """LBU at byte offset 1 zero-extends data_read_data[15:8] with bit 7 set."""
    dut.valid.value = 1
    dut.mem_read.value = 1
    dut.mem_write.value = 0
    dut.funct3.value = 0x4
    dut.addr.value = 0x89ABCDE1
    dut.store_data.value = 0xD4C3B2A1
    dut.data_read_data.value = 0x8493A2B1

    await Timer(1, unit="ns")

    expected = 0x000000A2
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"LBU offset 1: expected load_data=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
