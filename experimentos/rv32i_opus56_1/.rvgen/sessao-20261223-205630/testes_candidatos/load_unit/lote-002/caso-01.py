import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_lbu_addr_low_selects_highest_byte(dut):
    """LBU at byte offset 3 selects the most significant byte of the word."""
    mem_data = 0x8372F164
    addr_low = 0x3
    funct3 = 0x4  # LBU

    dut.mem_data.value = mem_data
    dut.addr_low.value = addr_low
    dut.funct3.value = funct3

    await Timer(1, unit="ns")

    observed = dut.load_data.value
    assert observed.is_resolvable, (
        f"LBU mem_data=0x{mem_data:08X} addr_low=0x{addr_low:X}: "
        f"expected load_data=0x00000083, observed undefined bits in {observed}"
    )

    # Full 32-bit check: byte 3 in bits 7:0, zeros in bits 31:8.
    expected = 0x00000083
    observed_int = int(observed)
    assert observed_int == expected, (
        f"LBU mem_data=0x{mem_data:08X} addr_low=0x{addr_low:X}: "
        f"expected load_data=0x{expected:08X}, "
        f"observed 0x{observed_int:08X}"
    )
