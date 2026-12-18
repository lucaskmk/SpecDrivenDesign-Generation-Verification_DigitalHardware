import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lb_sign_extend_high_byte_lane(dut):
    # Drive every input to a known value.
    dut.addr.value = 0x00001003
    dut.store_data_in.value = 0xA5C31E0F
    dut.read_data.value = 0x807F01FE
    dut.funct3.value = 0x0  # LB
    dut.is_load.value = 1
    dut.is_store.value = 0

    # Combinational settling.
    await Timer(1, unit="ns")

    # addr(1 downto 0) = 0x3 selects read_data(31 downto 24) = 0x80,
    # and LB sign-extends it to 0xFFFFFF80.
    assert int(dut.load_data.value) == 0xFFFFFF80, (
        f"expected load_data=0xFFFFFF80, observed 0x{int(dut.load_data.value):08X}"
    )
