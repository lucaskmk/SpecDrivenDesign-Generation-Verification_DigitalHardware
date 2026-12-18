import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_lb_sign_extend(dut):
    """Verify LB extracts byte lane 0x1 and sign-extends it to 32 bits."""
    dut.mem_data.value = 0xF4738211
    dut.addr_offset.value = 0x1
    dut.funct3.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    expected = 0xFFFFFF82
    assert observed == expected, (
        f"LB lane 0x1 mismatch: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
