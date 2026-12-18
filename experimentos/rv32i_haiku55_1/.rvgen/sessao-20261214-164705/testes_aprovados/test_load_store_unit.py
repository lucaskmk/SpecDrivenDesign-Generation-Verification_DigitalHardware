import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_lbu_selects_zero_extended_byte(dut):
    """LBU with addr=0x1 selects byte 1 (0x7F) of 0x3CA57F80 and zero-extends it."""
    # Drive every input to a known value before the first read.
    dut.addr.value = 0x1
    dut.funct3.value = 0x4            # LBU
    dut.store_data_in.value = 0x00000000
    dut.mem_read_word.value = 0x3CA57F80  # bytes 0..3 = 0x80, 0x7F, 0xA5, 0x3C

    # Combinational propagation: no clock, no reset.
    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    expected = 0x0000007F
    assert observed == expected, (
        f"LBU addr=0x1 expected load_data=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
