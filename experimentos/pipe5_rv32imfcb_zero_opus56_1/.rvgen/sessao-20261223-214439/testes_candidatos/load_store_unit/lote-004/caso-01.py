import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def word_store_halfword_aligned_address_is_misaligned(dut):
    """SW at byte offset 2 raises store_misaligned and suppresses data_write."""
    dut.valid.value = 1
    dut.mem_read.value = 0
    dut.mem_write.value = 1
    dut.funct3.value = 0x2
    dut.addr.value = 0x89ABCDE2
    dut.store_data.value = 0xD4C3B2A1
    dut.data_read_data.value = 0x8493A2B1

    await Timer(1, unit="ns")

    expected_flag = 1
    observed_flag = int(dut.store_misaligned.value)
    assert observed_flag == expected_flag, (
        f"SW at addr=0x89ABCDE2: expected store_misaligned={expected_flag}, "
        f"observed {observed_flag}"
    )

    expected_write = 0
    observed_write = int(dut.data_write.value)
    assert observed_write == expected_write, (
        f"SW at addr=0x89ABCDE2: expected data_write={expected_write}, "
        f"observed {observed_write}"
    )
