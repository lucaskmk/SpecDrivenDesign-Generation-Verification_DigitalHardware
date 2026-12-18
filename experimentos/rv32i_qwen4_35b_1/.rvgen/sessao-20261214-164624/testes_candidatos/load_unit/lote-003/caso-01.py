import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lbu_zero_extension_at_msb_byte_lane(dut):
    """
    Focal behavior: When load is active and the zero-extended byte operation
    (LBU, funct3="100") is selected, the byte lane chosen by the low address
    bits is routed to the low byte of result and every bit above it is driven
    to zero, never to the sign bit of the selected byte.

    Stimulus: Active LBU on the most-significant byte lane (addr(1:0)="11")
    of the reference word 0x87654321.  The selected byte is 0x87, whose bit 7
    is set, so sign-extension (LB) would yield 0xFFFFFF87 while zero-extension
    (LBU) must yield 0x00000087.  The two results diverge, providing a
    public-port witness that the fill bits are zeros, not ones.
    """
    # Reference word: all four bytes distinct (0x21, 0x43, 0x65, 0x87).
    # Most-significant byte = 0x87 (bit 7 = 1 → sign and zero fill diverge).
    dut.mem_data.value = 0x87654321
    dut.addr.value     = 0x00000003   # addr(1:0) = "11" → selects mem_data(31:24)
    dut.funct3.value   = 0x4          # "100" = LBU (zero-extended byte load)
    dut.load.value     = 1            # load active

    # Purely combinational unit: wait for settling.
    await Timer(1, unit="ns")

    expected = 0x00000087   # zero-extended: upper 24 bits are all zero
    actual   = int(dut.result.value)

    assert actual == expected, (
        f"LBU at most-significant byte lane (mem_data=0x87654321, addr=0x00000003): "
        f"expected 0x{expected:08X}, got 0x{actual:08X}. "
        f"Sign-extension (LB) would give 0xFFFFFF87; zero-extension must give 0x00000087."
    )
