import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sb_store_decode_asserts_write_and_byte_width(dut):
    """SB store decode: is_store=1 with funct3=000 asserts data_write and selects byte width."""
    # Drive every input to a known value before observing outputs.
    dut.is_store.value = 1
    dut.funct3.value = 0x0
    dut.effective_addr.value = 0x80001003
    dut.store_data.value = 0xE5A17C3B
    dut.read_data.value = 0xD4C3B2A1

    # Combinational component: allow propagation, then check.
    await Timer(1, unit="ns")

    assert int(dut.data_write.value) == 1, (
        f"expected data_write=1 for SB store, observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_width.value) == 0x0, (
        f"expected data_width=0x0 (byte) for SB store, observed 0x{int(dut.data_width.value):X}"
    )
