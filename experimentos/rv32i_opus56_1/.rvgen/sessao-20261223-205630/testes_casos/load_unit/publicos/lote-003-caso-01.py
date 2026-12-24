import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_lw_word_pass_through(dut):
    """LW at byte offset 3 returns the whole aligned word unmodified."""
    mem_data = 0x8372F164
    addr_low = 0x3
    funct3_lw = 0x2

    # Drive every input before the first observation.
    dut.mem_data.value = mem_data
    dut.addr_low.value = addr_low
    dut.funct3.value = funct3_lw

    # Purely combinational component: wait only for settling.
    await Timer(1, unit="ns")

    expected = 0x8372F164
    observed = dut.load_data.value

    assert observed.is_resolvable, (
        f"LW mem_data=0x{mem_data:08X} addr_low=0x{addr_low:X}: "
        f"expected fully resolved load_data=0x{expected:08X}, "
        f"observed undefined bits in {observed}"
    )

    observed_word = int(observed)
    assert observed_word == expected, (
        f"LW mem_data=0x{mem_data:08X} addr_low=0x{addr_low:X}: "
        f"expected load_data=0x{expected:08X}, "
        f"observed 0x{observed_word:08X}"
    )
