import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


NUM_EDGES = 8
READ_DATA_CONSTANT = 0x00000000


def resolved_int(signal, name, context):
    """Read a signal, requiring every bit to be resolved to 0 or 1."""
    text = str(signal.value)
    assert all(ch in "01" for ch in text), (
        f"{context}: {name} expected every bit resolved to 0 or 1, observed {text}"
    )
    return int(text, 2)


def fetch(program, pc):
    """Return the program word at the given PC from the Python-side ROM."""
    assert pc in program, (
        f"test ROM has no instruction at pc=0x{pc:08X}: "
        f"instr_addr left the expected sequential range"
    )
    return program[pc]


@cocotb.test()
async def test_nop_advances_pc_by_four_per_rising_edge(dut):
    """Out of reset, each rising edge that samples a NOP moves instr_addr to pc + 4."""
    # Nine NOPs: one per PC visited, including the PC after the last edge.
    program = assemble_rv32i(
        "addi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0"
    )

    # Drive every input to a known value before the first read.
    dut.rst.value = 1
    dut.instr_data.value = fetch(program, 0x00000000)
    dut.data_read_data.value = READ_DATA_CONSTANT

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset pulse, held across one rising edge.
    await Timer(1, unit="ns")
    pc = resolved_int(dut.instr_addr, "instr_addr", "during reset")
    assert pc == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{pc:08X}"
    )
    await RisingEdge(dut.clk)

    # Release reset at a falling edge, away from the rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    pc = resolved_int(
        dut.instr_addr, "instr_addr", "after reset release, before first rising edge"
    )
    assert pc == 0x00000000, (
        f"instr_addr after reset release (no edge yet): expected 0x00000000, "
        f"observed 0x{pc:08X}"
    )

    nop_word = fetch(program, pc)
    dut.instr_data.value = nop_word
    await Timer(2, unit="ns")

    # Still before the first rising edge: the PC must be held at zero.
    pc = resolved_int(dut.instr_addr, "instr_addr", "just before first rising edge")
    assert pc == 0x00000000, (
        f"instr_addr just before first rising edge: expected 0x00000000, "
        f"observed 0x{pc:08X}"
    )
    write = resolved_int(dut.data_write, "data_write", "NOP presented at pc=0x00000000")
    assert write == 0, (
        f"pc=0x00000000 instr_data=0x{nop_word:08X}: "
        f"data_write expected 0, observed {write}"
    )

    # Focal: every rising edge that samples the NOP adds exactly four.
    expected_pc = 0x00000000
    for edge in range(1, NUM_EDGES + 1):
        previous_pc = expected_pc
        instr = fetch(program, previous_pc)
        expected_pc = (previous_pc + 4) & 0xFFFFFFFF

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        pc = resolved_int(dut.instr_addr, "instr_addr", f"after rising edge {edge}")
        assert pc == expected_pc, (
            f"edge {edge}: pc=0x{previous_pc:08X} instr_data=0x{instr:08X}: "
            f"instr_addr expected 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )
        step = (pc - previous_pc) & 0xFFFFFFFF
        assert step == 0x00000004, (
            f"edge {edge}: pc=0x{previous_pc:08X} instr_data=0x{instr:08X}: "
            f"instr_addr step expected 0x00000004, observed 0x{step:08X}"
        )

        # Present the NOP for the new PC and check it is not a store.
        next_instr = fetch(program, pc)
        dut.instr_data.value = next_instr
        dut.data_read_data.value = READ_DATA_CONSTANT
        await Timer(1, unit="ns")

        write = resolved_int(
            dut.data_write, "data_write", f"NOP presented at pc=0x{pc:08X}"
        )
        assert write == 0, (
            f"pc=0x{pc:08X} instr_data=0x{next_instr:08X}: "
            f"data_write expected 0, observed {write}"
        )

        # Presenting the instruction must not move the PC without an edge.
        held_pc = resolved_int(
            dut.instr_addr, "instr_addr", f"holding after rising edge {edge}"
        )
        assert held_pc == expected_pc, (
            f"pc=0x{expected_pc:08X} instr_data=0x{next_instr:08X}: "
            f"instr_addr between edges expected 0x{expected_pc:08X}, "
            f"observed 0x{held_pc:08X}"
        )
