import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_unsigned_byte_load(dut):
    dut.read_data.value = 0x12348078
    dut.address_low.value = 0x1
    dut.width.value = 0x0
    dut.load_unsigned.value = 1

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x00000080, (
        f"Expected 0x00000080, observed 0x{observed:08X}"
    )
