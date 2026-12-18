import cocotb
from cocotb.triggers import Timer

# Load selector (funct3) for LB: signed byte load.
FUNCT3_LB = 0x0

# Memory word: byte 0 = 0x80 (MSB set), byte 1 = 0x7F, byte 2 = 0xA5, byte 3 = 0x3C.
# Bytes 1 and 3 have the MSB clear, so the lanes stay distinguishable.
MEM_WORD = 0x3CA57F80

# Lowest byte offset: byte selection is already witnessed by the LBU smoke test.
ADDR_LANE0 = 0x0

# Selected byte 0x80 sign-extended from bit 7 to bit 31.
EXPECTED_BYTE = 0x80
EXPECTED_LOAD = 0xFFFFFF80


@cocotb.test()
async def test_load_store_unit_lb_sign_extends_msb_set_byte(dut):
    """LB with addr=0x0 selects byte 0 (0x80, MSB set) of 0x3CA57F80 and sign-extends it to 0xFFFFFF80."""
    # Drive every input to a known value before the first sample.
    dut.addr.value = ADDR_LANE0
    dut.funct3.value = FUNCT3_LB
    dut.store_data_in.value = 0x00000000
    dut.mem_read_word.value = MEM_WORD

    # Combinational propagation: no clock, no reset.
    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)

    # Upper 24 bits must be the sign-extension pattern of the selected byte.
    observed_upper = (observed >> 8) & 0xFFFFFF
    assert observed_upper == 0xFFFFFF, (
        f"LB addr=0x0 word=0x{MEM_WORD:08X} expected load_data upper 24 bits "
        f"0xFFFFFF, observed 0x{observed_upper:06X}"
    )

    # Bits 7:0 must be the selected byte.
    observed_low = observed & 0xFF
    assert observed_low == EXPECTED_BYTE, (
        f"LB addr=0x0 word=0x{MEM_WORD:08X} expected load_data[7:0]=0x{EXPECTED_BYTE:02X}, "
        f"observed 0x{observed_low:02X}"
    )

    # Full word check.
    assert observed == EXPECTED_LOAD, (
        f"LB addr=0x0 word=0x{MEM_WORD:08X} expected load_data=0x{EXPECTED_LOAD:08X}, "
        f"observed 0x{observed:08X}"
    )
