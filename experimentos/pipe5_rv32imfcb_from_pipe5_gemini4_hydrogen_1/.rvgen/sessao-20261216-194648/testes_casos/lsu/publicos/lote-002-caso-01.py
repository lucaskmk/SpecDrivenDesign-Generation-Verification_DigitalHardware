import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_unsigned_byte_zero_extension(dut):
    """Verify LBU lane selection and zero-extension across all four byte offsets."""
    vectors = (
        (0x0, 0x12345681, 0x00000081),
        (0x0, 0x89ABCD15, 0x00000015),
        (0x1, 0x23459217, 0x00000092),
        (0x1, 0x9ABC268E, 0x00000026),
        (0x2, 0x34A35619, 0x000000A3),
        (0x2, 0xAD37CDEF, 0x00000037),
        (0x3, 0xB445672B, 0x000000B4),
        (0x3, 0x48DFE19C, 0x00000048),
    )

    dut.data_width.value = 0x0
    dut.load_unsigned.value = 1

    for addr_low, mem_read_data, expected in vectors:
        dut.addr_low.value = addr_low
        dut.mem_read_data.value = mem_read_data

        await Timer(1, unit="ns")

        observed = int(dut.load_data.value)
        assert observed == expected, (
            f"LBU load_data mismatch for addr_low=0x{addr_low:X}, "
            f"mem_read_data=0x{mem_read_data:08X}: "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )
