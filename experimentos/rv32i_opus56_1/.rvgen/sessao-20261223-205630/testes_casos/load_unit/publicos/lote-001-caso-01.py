import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_lbu_zero_extends_negative_byte(dut):
    """LBU at byte offset 1 zero-extends byte 0xF1, whose sign bit is set."""
    mem_data = 0x8372F164
    addr_low = 0x1
    funct3_lbu = 0x4

    dut.mem_data.value = mem_data
    dut.addr_low.value = addr_low
    dut.funct3.value = funct3_lbu

    await Timer(1, unit="ns")

    # Exact 32-bit comparison: low byte is 0xF1 and bits 31..8 are zero.
    # Comparing the raw value also fails cleanly on undefined output bits.
    expected = 0x000000F1
    observed = dut.load_data.value
    assert observed == expected, (
        f"LBU mem_data=0x{mem_data:08X} addr_low=0x{addr_low:X} "
        f"funct3=0x{funct3_lbu:X}: "
        f"expected load_data=0x{expected:08X}, observed {observed}"
    )
