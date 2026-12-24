import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_lhu_selects_upper_halfword(dut):
    """LHU at byte offset 3 places the upper halfword in the low 16 bits, zero-extended."""
    mem_data = 0x8372F164
    addr_low = 0x3
    funct3_lhu = 0x5

    dut.mem_data.value = mem_data
    dut.addr_low.value = addr_low
    dut.funct3.value = funct3_lhu

    # Purely combinational DUT: only a settling delay is needed.
    await Timer(1, unit="ns")

    expected = 0x00008372
    observed = dut.load_data.value
    context = (
        f"LHU mem_data=0x{mem_data:08X} addr_low=0x{addr_low:X} "
        f"funct3=0x{funct3_lhu:X}"
    )

    assert observed.is_resolvable, (
        f"{context}: expected load_data=0x{expected:08X}, "
        f"observed undefined bits in {observed}"
    )

    observed_int = int(observed)
    assert observed_int == expected, (
        f"{context}: expected load_data=0x{expected:08X}, "
        f"observed 0x{observed_int:08X}"
    )
