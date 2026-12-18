"""C4 word pass-through test for the purely combinational entity `load_align`."""

import cocotb
from cocotb.triggers import Timer


def _read_u32(signal, name):
    """Read a 32-bit output and assert it is fully defined (no U/X/Z)."""
    value = signal.value
    assert value is not None, f"{name} is not driven"
    try:
        return int(value)
    except ValueError:
        raise AssertionError(
            f"{name} contains an undefined or high-impedance level"
        )


@cocotb.test()
async def test_word_pass_through(dut):
    # Drive every input port of the entity to a known value.
    # W1 = 0xF09A3C17 has mutually distinguishable bytes and halfwords.
    dut.data_read_data.value = 0xF09A3C17
    dut.data_addr.value = 0x00000002
    dut.load_sel.value = 0x2  # LW: whole word, no extension
    dut.store_data.value = 0xDEADBEEF  # unrelated to the loaded word

    # The component has no clock: let the combinational outputs settle.
    await Timer(1, unit="ns")

    # Under the word-load selector, load_data equals data_read_data
    # bit-for-bit over the full 32-bit width.
    observed_load = _read_u32(dut.load_data, "load_data")
    assert observed_load == 0xF09A3C17, (
        f"expected load_data 0xF09A3C17, observed 0x{observed_load:08X}"
    )

    # write_data forwards store_data unchanged over the full 32-bit width.
    observed_store = _read_u32(dut.write_data, "write_data")
    assert observed_store == 0xDEADBEEF, (
        f"expected write_data 0xDEADBEEF, observed 0x{observed_store:08X}"
    )
