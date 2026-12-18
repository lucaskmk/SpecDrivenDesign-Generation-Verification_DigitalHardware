import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_sw_passes_full_word_through(dut):
    """SW (funct3=0x2) at addr=0x0: store_data_out equals all 32 bits of store_data_in."""
    # Drive every input to a known value before the first observation.
    # The component is combinational, so no clock or reset is used.
    dut.addr.value = 0x0                      # lowest in-contract SW offset
    dut.funct3.value = 0x2                    # SW
    dut.store_data_in.value = 0xDEADBEEF      # four distinct bytes, nonzero upper half
    dut.mem_read_word.value = 0x00000000      # fixed control value, not used by SW

    # Allow combinational propagation with no clock edge.
    await Timer(1, unit="ns")

    observed = int(dut.store_data_out.value)
    expected = 0xDEADBEEF
    assert observed == expected, (
        f"SW addr=0x0 expected store_data_out=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
