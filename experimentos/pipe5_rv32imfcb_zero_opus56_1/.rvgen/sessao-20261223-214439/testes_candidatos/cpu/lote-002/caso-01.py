import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_single_aligned_word_store_commits_once_three_cycles_after_fetch(dut):
    """One aligned SW gives one write, three cycles after its fetch."""

    def encode_addi(rd, rs1, imm):
        """Encode the 32-bit form of addi rd, rs1, imm."""
        return (
            ((imm & 0xFFF) << 20)
            | ((rs1 & 0x1F) << 15)
            | ((rd & 0x1F) << 7)
            | 0x13
        )

    def encode_sw(rs2, imm, rs1):
        """Encode the 32-bit form of sw rs2, imm(rs1)."""
        return (
            (((imm >> 5) & 0x7F) << 25)
            | ((rs2 & 0x1F) << 20)
            | ((rs1 & 0x1F) << 15)
            | (0x2 << 12)
            | ((imm & 0x1F) << 7)
            | 0x23
        )

    store_offset = 0x000005A4
    program = [
        encode_addi(1, 0, 0x11),
        encode_addi(2, 0, 0x12),
        encode_addi(3, 0, 0x13),
        encode_sw(0, store_offset, 0),
        encode_addi(4, 0, 0x14),
        encode_addi(5, 0, 0x15),
        encode_addi(6, 0, 0x16),
        encode_addi(7, 0, 0x17),
        encode_addi(8, 0, 0x18),
        encode_addi(9, 0, 0x19),
        encode_addi(10, 0, 0x1A),
        encode_addi(11, 0, 0x1B),
    ]
    filler = encode_addi(0, 0, 0)
    expected_words = 12
    store_pc = 4 * 3
    # One fetch per cycle: the window ends with the last program instruction.
    observed_cycles = len(program)

    assert len(program) == expected_words, (
        f"assembled program: expected {expected_words} words, "
        f"observed {len(program)}"
    )
    for index, word in enumerate(program + [filler]):
        assert word & 0x3 == 0x3, (
            f"word {index}: expected a 32-bit encoding, "
            f"observed 0x{word:08X}"
        )

    def read_defined(signal, name, cycle):
        """Read an output as an integer, rejecting undefined bits."""
        text = str(signal.value)
        assert text and set(text) <= {"0", "1"}, (
            f"cycle {cycle}: {name} expected a defined value, observed {text}"
        )
        return int(signal.value)

    def fetch_word(address):
        """Return the ROM word, with an inert instruction outside the program."""
        assert address % 4 == 0, (
            "instr_addr: expected a word-aligned address in uncompressed code, "
            f"observed 0x{address:08X}"
        )
        index = address // 4
        return program[index] if index < len(program) else filler

    # Asynchronous reset, applied and released while clk is low.
    dut.clk.value = 0
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(5, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    store_fetch_cycles = []
    writes = []

    for cycle in range(observed_cycles):
        # Asynchronous ROM response to the settled fetch address.
        address = read_defined(dut.instr_addr, "instr_addr", cycle)
        dut.instr_data.value = fetch_word(address)
        if address == store_pc:
            store_fetch_cycles.append(cycle)

        await Timer(4, unit="ns")
        dut.clk.value = 0
        await Timer(4, unit="ns")

        # Settled values here are those seen by the rising edge ending the cycle.
        if read_defined(dut.data_write, "data_write", cycle) == 1:
            writes.append(
                (
                    cycle,
                    read_defined(dut.data_addr, "data_addr", cycle),
                    read_defined(dut.data_width, "data_width", cycle),
                    read_defined(dut.data_write_data, "data_write_data", cycle),
                )
            )

        # No edge after the last cycle, so nothing beyond the program is fetched.
        if cycle < observed_cycles - 1:
            dut.clk.value = 1
            await Timer(1, unit="ns")

    # Support check: the store's fetch provides the timing reference.
    assert len(store_fetch_cycles) == 1, (
        f"store fetch at 0x{store_pc:08X}: expected exactly one cycle, "
        f"observed cycles {store_fetch_cycles}"
    )
    expected_commit = store_fetch_cycles[0] + 3
    assert expected_commit < observed_cycles - 1, (
        f"store commit: expected inside the {observed_cycles}-cycle window, "
        f"observed expected cycle {expected_commit}"
    )

    write_cycles = [entry[0] for entry in writes]
    assert write_cycles == [expected_commit], (
        f"data_write asserted: expected only in cycle {expected_commit}, "
        f"observed in cycles {write_cycles}"
    )

    _, address, width, data = writes[0]
    assert address == store_offset, (
        f"data_addr in store commit: expected 0x{store_offset:08X}, "
        f"observed 0x{address:08X}"
    )
    assert width == 0x2, (
        f"data_width in store commit: expected 0x2, observed 0x{width:X}"
    )
    assert data == 0x00000000, (
        f"data_write_data in store commit: expected 0x00000000, "
        f"observed 0x{data:08X}"
    )
