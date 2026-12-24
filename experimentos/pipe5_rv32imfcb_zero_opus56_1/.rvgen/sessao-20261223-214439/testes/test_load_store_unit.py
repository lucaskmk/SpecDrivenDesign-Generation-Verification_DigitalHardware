import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_signed_byte_load(dut):
    """LB at byte offset 1 selects data_read_data[15:8] and sign-extends it."""
    dut.valid.value = 1
    dut.mem_read.value = 1
    dut.mem_write.value = 0
    dut.funct3.value = 0x0
    dut.addr.value = 0x89ABCDE1
    dut.store_data.value = 0xD4C3B2A1
    dut.data_read_data.value = 0x8493A2B1

    await Timer(1, unit="ns")

    expected = 0xFFFFFFA2
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"LB offset 1: expected load_data=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
