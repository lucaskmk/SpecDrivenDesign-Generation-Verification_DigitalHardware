import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_store_sb_passes_store_data_and_reports_byte_width(dut):
    """C_store control class: SB store must forward store_data_in unchanged
    and report byte width (data_width = 0x0), while the load path stays inactive.
    """
    # Single active store tuple (C_store):
    #   is_load = 0, is_store = 1, funct3 = 0x0 selects SB (byte-width store).
    # An arbitrary aligned store address, an arbitrary 32-bit store_data_in
    # and an arbitrary read_data complete the tuple.
    dut.addr.value = 0x00004000
    dut.store_data_in.value = 0xA5C31E0F
    dut.read_data.value = 0x807F01FE
    dut.funct3.value = 0x0
    dut.is_load.value = 0
    dut.is_store.value = 1

    # Purely combinational component: let the outputs settle.
    await Timer(1, unit="ns")

    # store_data_out is the full 32-bit store_data_in, bit-for-bit identical:
    # no shift, no mask, no byte placement.
    observed_store = int(dut.store_data_out.value)
    assert observed_store == 0xA5C31E0F, (
        f"expected store_data_out=0xA5C31E0F, observed 0x{observed_store:08X}"
    )

    # SB conveys its width solely through data_width, encoded as 0x0 for byte.
    observed_width = int(dut.data_width.value)
    assert observed_width == 0x0, (
        f"expected data_width=0x0 (byte), observed 0x{observed_width:X}"
    )

    # The load path is inactive for a store tuple: load_data reads as zero.
    observed_load = int(dut.load_data.value)
    assert observed_load == 0x00000000, (
        f"expected load_data=0x00000000, observed 0x{observed_load:08X}"
    )
