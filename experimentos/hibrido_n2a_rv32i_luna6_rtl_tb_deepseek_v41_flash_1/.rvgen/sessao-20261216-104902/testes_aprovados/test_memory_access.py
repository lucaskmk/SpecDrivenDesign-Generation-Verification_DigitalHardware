import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_data_addr_routes_effective_addr(dut):
    """data_addr must equal effective_addr exactly, including low bits."""
    dut.is_store.value = 0
    dut.funct3.value = 0x2
    dut.effective_addr.value = 0x80001003
    dut.store_data.value = 0xE5A17C3B
    dut.read_data.value = 0xD4C3B2A1

    await Timer(1, unit="ns")

    assert int(dut.data_addr.value) == 0x80001003, (
        f"expected data_addr=0x80001003, observed 0x{int(dut.data_addr.value):08X}"
    )
