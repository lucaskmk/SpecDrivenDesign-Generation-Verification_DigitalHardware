import cocotb
from cocotb.triggers import Timer


def encode_c_li(rd, imm):
    """Encode C.LI rd, imm (quadrant 1, funct3 = 010) as a 16-bit halfword."""
    assert 1 <= rd <= 31, f"C.LI rd: expected 1..31, observed {rd}"
    assert -32 <= imm <= 31, f"C.LI imm: expected -32..31, observed {imm}"
    imm6 = imm & 0x3F
    return (
        0x4001
        | (((imm6 >> 5) & 0x1) << 12)
        | ((rd & 0x1F) << 7)
        | ((imm6 & 0x1F) << 2)
    )


@cocotb.test()
async def test_compressed_fetch_advances_by_two(dut):
    """Straight-line 16-bit code advances instr_addr by two at both alignments."""
    destinations = [8, 9, 10, 11, 12, 13, 14, 15]
    count = len(destinations)
    size = 2 * count

    # c.li x8, 1 ; c.li x9, 2 ; ... ; c.li x15, 8, packed as halfwords.
    rom = b"".join(
        encode_c_li(rd, index + 1).to_bytes(2, "little")
        for index, rd in enumerate(destinations)
    )

    # Stimulus sanity: exactly the planned compressed instructions, no others.
    assert len(rom) == size, (
        f"program size: expected {size} bytes, observed {len(rom)} bytes"
    )
    for offset in range(0, size, 2):
        halfword = rom[offset] | (rom[offset + 1] << 8)
        assert (halfword & 0x3) != 0x3, (
            f"program halfword at 0x{offset:08X}: expected a 16-bit encoding, "
            f"observed 0x{halfword:04X}"
        )

    # C.NOP (0x0001) fills every location after the program.
    c_nop = (0x01, 0x00)

    def fetch(address):
        """Return the four consecutive little-endian bytes from address."""
        value = 0
        for lane in range(4):
            position = (address + lane) & 0xFFFFFFFF
            byte = rom[position] if position < size else c_nop[position & 0x1]
            value |= byte << (8 * lane)
        return value & 0xFFFFFFFF

    # Asynchronous reset with clk low; every input is driven.
    dut.clk.value = 0
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = fetch(0)
    dut.rst.value = 1
    await Timer(5, unit="ns")

    # Release reset away from any rising edge: this starts cycle 0.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    previous = None
    observed_bit1 = set()

    for cycle in range(count):
        address = int(dut.instr_addr.value)
        expected = 0x00000000 if previous is None else previous + 2
        assert address == expected, (
            f"instr_addr in cycle {cycle}: expected 0x{expected:08X}, "
            f"observed 0x{address:08X}"
        )

        # Asynchronous ROM response within the same cycle.
        dut.instr_data.value = fetch(address)
        await Timer(4, unit="ns")

        settled = int(dut.instr_addr.value)
        assert settled == expected, (
            f"instr_addr before the edge ending cycle {cycle}: "
            f"expected 0x{expected:08X}, observed 0x{settled:08X}"
        )

        observed_bit1.add((address >> 1) & 0x1)
        previous = address

        # No edge follows the fetch of the last programmed instruction.
        if cycle < count - 1:
            dut.clk.value = 1
            await Timer(5, unit="ns")
            dut.clk.value = 0
            await Timer(1, unit="ns")

    assert observed_bit1 == {0, 1}, (
        "instr_addr bit 1 values: expected both 0 and 1, "
        f"observed {sorted(observed_bit1)}"
    )

    # Leave the DUT in reset with clk low.
    dut.rst.value = 1
    await Timer(1, unit="ns")
