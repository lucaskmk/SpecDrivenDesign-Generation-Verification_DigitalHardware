import cocotb
from cocotb.triggers import Timer


def encode_addi(rd, rs1, imm):
    """Encode the 32-bit instruction addi rd, rs1, imm."""
    return (
        ((imm & 0xFFF) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((rd & 0x1F) << 7)
        | 0x13
    )


def encode_jal(rd, offset):
    """Encode the 32-bit instruction jal rd, offset (byte offset from pc)."""
    return (
        (((offset >> 20) & 0x1) << 31)
        | (((offset >> 1) & 0x3FF) << 21)
        | (((offset >> 11) & 0x1) << 20)
        | (((offset >> 12) & 0xFF) << 12)
        | ((rd & 0x1F) << 7)
        | 0x6F
    )


@cocotb.test()
async def test_jal_redirects_fetch_to_target_three_cycles_after_fetch(dut):
    """JAL fetched in cycle n makes instr_addr equal its target in cycle n + 3."""
    # Every support instruction is 32 bits wide and reads only x0.
    prefix = [encode_addi(1 + i, 0, 1 + i) for i in range(3)]
    skipped = [encode_addi(4 + i, 0, 0x10 + i) for i in range(8)]
    target_path = [encode_addi(12 + i, 0, 0x20 + i) for i in range(10)]

    jal_address = 4 * len(prefix)
    target_address = jal_address + 4 + 4 * len(skipped)
    sequential_address = jal_address + 12
    instruction_count = len(prefix) + 1 + len(skipped) + len(target_path)

    jal_word = encode_jal(0, target_address - jal_address)
    program = prefix + [jal_word] + skipped + target_path
    rom = b"".join(word.to_bytes(4, "little") for word in program)

    assert len(rom) == 4 * instruction_count, (
        f"program image size: expected 0x{4 * instruction_count:08X} bytes, "
        f"observed 0x{len(rom):08X}"
    )

    def fetch(address):
        """Return the four consecutive little-endian bytes at address."""
        if address + 4 <= len(rom):
            return int.from_bytes(rom[address:address + 4], "little")
        return 0x0000006F  # Contract value for unprogrammed ROM.

    # Check the served contents, not only the size, before running the DUT.
    known_words = {
        0x00000000: 0x00100093,  # addi x1, x0, 1
        jal_address: 0x0240006F,  # jal x0, +0x24
        target_address: 0x02000613,  # addi x12, x0, 0x20
    }
    for address, expected_word in known_words.items():
        assert fetch(address) == expected_word, (
            f"ROM word at 0x{address:08X}: expected 0x{expected_word:08X}, "
            f"observed 0x{fetch(address):08X}"
        )
    for address in range(0, len(rom), 4):
        assert fetch(address) & 0x3 == 0x3, (
            f"ROM word at 0x{address:08X}: expected a 32-bit encoding with "
            f"low bits 0x3, observed 0x{fetch(address):08X}"
        )

    async def settle_and_sample():
        """Answer the current fetch and return the settled fetch address."""
        await Timer(1, unit="ns")
        dut.instr_data.value = fetch(int(dut.instr_addr.value))
        await Timer(1, unit="ns")
        return int(dut.instr_addr.value)

    # Asynchronous reset with clk low; release it away from a rising edge.
    dut.clk.value = 0
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = fetch(0)
    dut.rst.value = 1
    await Timer(5, unit="ns")
    dut.rst.value = 0

    # trace[k] is instr_addr in cycle k, sampled before the next rising edge.
    # The window ends before fetch can leave the programmed target path.
    window_cycles = 12
    trace = [await settle_and_sample()]
    for _ in range(1, window_cycles):
        await Timer(3, unit="ns")
        dut.clk.value = 1
        trace.append(await settle_and_sample())
        await Timer(3, unit="ns")
        dut.clk.value = 0

    trace_text = ", ".join(f"0x{address:08X}" for address in trace)

    # The single cycle that fetches the JAL is the timing reference n.
    jal_cycles = [k for k, address in enumerate(trace) if address == jal_address]
    assert len(jal_cycles) == 1, (
        f"JAL address 0x{jal_address:08X}: expected in exactly one cycle, "
        f"observed in cycles {jal_cycles}; trace: {trace_text}"
    )

    n = jal_cycles[0]
    assert n + 3 < window_cycles, (
        f"JAL fetch cycle: expected n + 3 below {window_cycles}, "
        f"observed n = {n}; trace: {trace_text}"
    )

    observed = trace[n + 3]
    assert observed != sequential_address, (
        f"instr_addr in cycle n + 3 (n = {n}): expected JAL target "
        f"0x{target_address:08X}, observed sequential address "
        f"0x{observed:08X}; trace: {trace_text}"
    )
    assert observed == target_address, (
        f"instr_addr in cycle n + 3 (n = {n}): expected JAL target "
        f"0x{target_address:08X}, observed 0x{observed:08X}; trace: {trace_text}"
    )
