import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_word_load_passes_read_data_through(dut):
    """A recognized word load returns the complete read_data word unchanged,
    regardless of the effective address low bits."""
    # Recognized word-load selector: is_store = 0, funct3 = 010 (LW).
    dut.is_store.value = 0
    dut.funct3.value = 0x2
    dut.store_data.value = 0xE5A17C3B
    dut.read_data.value = 0xD4C3B2A1

    # Vary only the low address bits; the full read word must pass through.
    for low_bits in (0x0, 0x1, 0x2, 0x3):
        effective_addr = 0x80001000 | low_bits
        dut.effective_addr.value = effective_addr

        await Timer(1, unit="ns")

        observed = int(dut.load_data.value)
        assert observed == 0xD4C3B2A1, (
            f"expected load_data=0xD4C3B2A1 for word load at "
            f"effective_addr=0x{effective_addr:08X}, "
            f"observed 0x{observed:08X}"
        )
