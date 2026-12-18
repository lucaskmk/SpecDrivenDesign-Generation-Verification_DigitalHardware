import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_word_load_selects_word_access_width(dut):
    """A recognized word load (is_store=0, funct3=010) selects word access width."""
    # Load-mode, word-load selector scenario; all other inputs held fixed.
    dut.is_store.value = 0
    dut.funct3.value = 0x2
    dut.effective_addr.value = 0x80001003
    dut.store_data.value = 0xE5A17C3B
    dut.read_data.value = 0xD4C3B2A1

    await Timer(1, unit="ns")

    observed = int(dut.data_width.value)
    assert observed == 0x2, (
        f"expected data_width=0x2 for word load, observed 0x{observed:X}"
    )
