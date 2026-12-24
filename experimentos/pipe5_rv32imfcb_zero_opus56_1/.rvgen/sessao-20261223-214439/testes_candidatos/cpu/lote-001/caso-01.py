from collections.abc import Mapping

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


CLOCK_PERIOD_NS = 10

# Every instruction reads only x0 and writes its own destination register, so
# there is no dependency, memory access, control transfer or multicycle work.
PROGRAM_LINES = (
    "addi x1, x0, 17",
    "xori x2, x0, 34",
    "ori x3, x0, 51",
    "andi x4, x0, 68",
    "slti x5, x0, 85",
    "sltiu x6, x0, 102",
    "addi x7, x0, 119",
    "xori x8, x0, 136",
)

SELF_JUMP_SOURCE = "halt:\n    jal x0, halt\n"


def assemble_words(source, expected_count):
    """Assemble source and require only uncompressed 32-bit instructions."""
    image = assemble_rv32imfcb_zicond_zicsr(source)
    # An address-to-word mapping iterates over its addresses, so take the
    # instruction words explicitly, in ascending address order.
    if isinstance(image, Mapping):
        words = [int(image[address]) for address in sorted(image)]
    else:
        words = [int(word) for word in image]
    assert len(words) == expected_count, (
        f"assembled word count: expected {expected_count}, observed {len(words)}"
    )
    for index, word in enumerate(words):
        assert 0 <= word <= 0xFFFFFFFF, (
            f"word {index} must fit in 32 bits, observed {word:#x}"
        )
        assert word & 0x3 == 0x3, (
            f"word {index} must be a 32-bit instruction, observed 0x{word:08X}"
        )
    return words


def read_fetch_address(dut, cycle):
    """Return instr_addr as an integer, failing clearly if it is undefined."""
    value = dut.instr_addr.value
    assert value.is_resolvable, (
        f"instr_addr in cycle {cycle}: expected a defined value, observed {value}"
    )
    return int(value)


@cocotb.test()
async def test_sequential_32bit_fetch_advances_by_four_after_reset(dut):
    """After reset release, straight-line 32-bit code advances fetch by four."""
    program = assemble_words("\n".join(PROGRAM_LINES) + "\n", len(PROGRAM_LINES))
    self_jump = assemble_words(SELF_JUMP_SOURCE, 1)[0]
    rom = {4 * index: word for index, word in enumerate(program)}

    # Drive every input to a known value before the clock starts.
    dut.rst.value = 1
    dut.instr_data.value = rom[0x00000000]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, CLOCK_PERIOD_NS, unit="ns").start())

    # Hold reset across a rising edge, then release it away from any rising edge.
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")
    dut.rst.value = 0

    # Cycle 0 runs from reset release to the first rising edge. The window ends
    # while the last program instruction is fetched, before any self-jump.
    for cycle in range(len(program)):
        if cycle > 0:
            await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        expected = 4 * cycle
        observed = read_fetch_address(dut, cycle)
        assert observed == expected, (
            f"instr_addr in cycle {cycle} after reset release: "
            f"expected 0x{expected:08X}, observed 0x{observed:08X}"
        )

        # Instruction memory answers the current address within the same cycle.
        dut.instr_data.value = rom.get(observed, self_jump)
        await Timer(1, unit="ns")

        settled = read_fetch_address(dut, cycle)
        assert settled == expected, (
            f"instr_addr in cycle {cycle} after the memory response: "
            f"expected 0x{expected:08X}, observed 0x{settled:08X}"
        )
