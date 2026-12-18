import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_smoke(dut):
    dut.raw_data.value = 0x8A7BC31E
    dut.addr_offset.value = 0x1
    dut.width.value = 0x0
    dut.is_unsigned.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    expected = 0xFFFFFFC3
    assert observed == expected, (
        f"load_data mismatch for LB at addr_offset 0x1: "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )
