import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_smoke(dut):
    """Smoke test: LB of byte lane 1 of 0x8A7B9C5D sign-extends to 0xFFFFFF9C."""
    # Drive every input to a known value (entity is purely combinational:
    # no clk and no rst ports exist).
    dut.data_read_data.value = 0x8A7B9C5D
    dut.addr_low.value = 0x1
    dut.mem_width.value = 0x0
    dut.load_unsigned.value = 0

    # Wait for combinational settling.
    await Timer(1, unit="ns")

    expected = 0xFFFFFF9C
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"load_data mismatch for data_read_data=0x8A7B9C5D, addr_low=0x1, "
        f"mem_width=0x0, load_unsigned=0: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
