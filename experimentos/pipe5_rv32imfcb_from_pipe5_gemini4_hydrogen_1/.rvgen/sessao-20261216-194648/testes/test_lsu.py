import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_smoke(dut):
    """Verify combinational LB byte lane selection and sign extension."""
    dut.addr_low.value = 0x1
    dut.data_width.value = 0x0
    dut.load_unsigned.value = 0
    dut.mem_read_data.value = 0x12348056

    await Timer(1, unit="ns")

    expected = 0xFFFFFF80
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"load_data mismatch for LB at addr_low=0x1: "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )
