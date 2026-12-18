import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lbu_zero_extend_high_byte_lane(dut):
    # Support tuple: active load (is_load=1, is_store=0), addr(1 downto 0)=0x3
    # selects the high byte lane read_data(31 downto 24), and read_data's high
    # byte 0x80 has bit 7 set so the extension mode is observable.
    # New factor: funct3 selects LBU, so the selected byte must be zero-extended.
    dut.addr.value = 0x00001003
    dut.store_data_in.value = 0xA5C31E0F
    dut.read_data.value = 0x807F01FE
    dut.funct3.value = 0x4  # LBU
    dut.is_load.value = 1
    dut.is_store.value = 0

    # Combinational settling.
    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    observed_low_byte = observed & 0xFF
    observed_upper_bits = (observed >> 8) & 0xFFFFFF

    assert observed_low_byte == 0x80, (
        "expected load_data(7 downto 0)=0x80 (high byte lane of "
        f"read_data=0x807F01FE), observed load_data=0x{observed:08X}"
    )

    assert observed_upper_bits == 0x000000, (
        "expected load_data(31 downto 8)=0x000000 (zero extension for LBU), "
        f"observed load_data=0x{observed:08X}"
    )
