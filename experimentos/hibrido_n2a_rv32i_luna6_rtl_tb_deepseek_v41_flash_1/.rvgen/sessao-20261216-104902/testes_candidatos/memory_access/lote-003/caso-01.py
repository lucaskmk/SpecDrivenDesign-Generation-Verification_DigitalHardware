import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_lb_selector_produces_byte_width(dut):
    """In load mode, the recognized LB selector (funct3=000) yields byte access width."""
    # Load mode with the recognized LB selector.
    dut.is_store.value = 0
    dut.funct3.value = 0x0
    # Distinguishable, non-trivial values for the remaining inputs.
    dut.effective_addr.value = 0x80001003
    dut.store_data.value = 0xE5A17C3B
    dut.read_data.value = 0xD4C3B2A1

    await Timer(1, unit="ns")

    observed_width = int(dut.data_width.value)
    assert observed_width == 0x0, (
        f"expected data_width=0x0 (byte) for LB selector, "
        f"observed 0x{observed_width:X}"
    )
