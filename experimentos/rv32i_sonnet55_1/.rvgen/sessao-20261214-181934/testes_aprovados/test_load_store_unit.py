import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_store_unit_lb_sign_extend(dut):
    """Smoke test: LB selects lane 2 of 0x8C7D6E9F (0x7D) from data_read_data."""
    # Drive every input to a known value (no clock or reset on this entity)
    dut.addr.value = 0x00000002
    dut.store_data.value = 0xDEADBEEF
    dut.funct3.value = 0x0          # LB
    dut.mem_write.value = 0
    dut.width_in.value = 0x0
    dut.data_read_data.value = 0x8C7D6E9F

    await Timer(1, unit="ns")

    # LB at addr[1:0] = 0x2 selects lane 2 = 0x7D, which is positive
    expected = 0x0000007D
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"LB lane 2 load_data mismatch: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )
