import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


NUM_SUPPORT_NOPS = 4
HALT_PC = 0x00000010  # address reached after the four support NOPs
NUM_HALT_EDGES = 5
READ_DATA_CONSTANT = 0x8A7B9C5D
WORD_WIDTH_CODE = 0x2


def read_resolved(signal, name, pc, instr):
    """Return the integer value of a port, requiring every bit to be 0 or 1."""
    value = signal.value
    text = str(value)
    assert all(ch in "01" for ch in text), (
        f"{name} has unresolved bits at pc=0x{pc:08X}, instr_data=0x{instr:08X}: "
        f"expected only resolved bits, observed '{text}'"
    )
    return int(value)


def check_halt_outputs(dut, instr, phase):
    """Check all public observations while the self-targeting JAL is presented."""
    pc = read_resolved(dut.instr_addr, "instr_addr", HALT_PC, instr)
    assert pc != (HALT_PC + 4) & 0xFFFFFFFF, (
        f"{phase}: PC advanced by four instead of holding: pc=0x{HALT_PC:08X}, "
        f"instr_data=0x{instr:08X}, expected instr_addr=0x{HALT_PC:08X}, "
        f"observed 0x{pc:08X}"
    )
    assert pc != 0x00000000, (
        f"{phase}: PC returned to zero instead of holding: pc=0x{HALT_PC:08X}, "
        f"instr_data=0x{instr:08X}, expected instr_addr=0x{HALT_PC:08X}, "
        f"observed 0x{pc:08X}"
    )
    assert pc == HALT_PC, (
        f"{phase}: instr_addr mismatch: pc=0x{HALT_PC:08X}, "
        f"instr_data=0x{instr:08X}, expected 0x{HALT_PC:08X}, observed 0x{pc:08X}"
    )

    write = read_resolved(dut.data_write, "data_write", pc, instr)
    assert write == 0, (
        f"{phase}: data_write mismatch: pc=0x{pc:08X}, instr_data=0x{instr:08X}, "
        f"expected 0x0, observed 0x{write:X}"
    )

    addr = read_resolved(dut.data_addr, "data_addr", pc, instr)
    assert addr == HALT_PC, (
        f"{phase}: data_addr mismatch (pc plus zero J offset): pc=0x{pc:08X}, "
        f"instr_data=0x{instr:08X}, expected 0x{HALT_PC:08X}, observed 0x{addr:08X}"
    )

    width = read_resolved(dut.data_width, "data_width", pc, instr)
    assert width == WORD_WIDTH_CODE, (
        f"{phase}: data_width mismatch: pc=0x{pc:08X}, instr_data=0x{instr:08X}, "
        f"expected 0x{WORD_WIDTH_CODE:X}, observed 0x{width:X}"
    )


@cocotb.test()
async def test_jal_x0_zero_offset_holds_pc(dut):
    """JAL x0 with zero offset at a non-zero PC keeps instr_addr unchanged on every edge."""
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "done: jal x0, done"
    )
    assert HALT_PC in program and max(program) == HALT_PC, (
        f"program layout: expected halt jump at 0x{HALT_PC:08X}, "
        f"observed last address 0x{max(program):08X}"
    )
    halt_instr = program[HALT_PC]

    # Drive every input to a known value and assert the asynchronous reset.
    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = READ_DATA_CONSTANT
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    pc = read_resolved(dut.instr_addr, "instr_addr", 0, program[0])
    assert pc == 0x00000000, (
        f"support reset: instr_data=0x{program[0]:08X}, expected instr_addr "
        f"0x00000000, observed 0x{pc:08X}"
    )

    # Release the reset away from the rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: step through the NOPs to reach the non-zero halt address.
    for step in range(NUM_SUPPORT_NOPS):
        expected_pc = 4 * step
        pc = read_resolved(dut.instr_addr, "instr_addr", expected_pc, program[expected_pc])
        assert pc == expected_pc, (
            f"support NOP step {step}: instr_data=0x{program[expected_pc]:08X}, "
            f"expected instr_addr 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )
        dut.instr_data.value = program[pc]
        dut.data_read_data.value = READ_DATA_CONSTANT
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Focal: the PC is at the non-zero halt address before the first jump edge.
    pc = read_resolved(dut.instr_addr, "instr_addr", HALT_PC, halt_instr)
    assert pc == HALT_PC, (
        f"before first jump edge: instr_data=0x{halt_instr:08X}, expected "
        f"instr_addr 0x{HALT_PC:08X}, observed 0x{pc:08X}"
    )
    dut.instr_data.value = program[pc]
    dut.data_read_data.value = READ_DATA_CONSTANT
    await Timer(1, unit="ns")
    check_halt_outputs(dut, halt_instr, "before first jump edge")

    for edge in range(1, NUM_HALT_EDGES + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        # instr_addr must hold right after the edge.
        pc = read_resolved(dut.instr_addr, "instr_addr", HALT_PC, halt_instr)
        assert pc == HALT_PC, (
            f"after jump edge {edge}: pc=0x{HALT_PC:08X}, "
            f"instr_data=0x{halt_instr:08X}, expected instr_addr "
            f"0x{HALT_PC:08X} (not 0x{HALT_PC + 4:08X}, not 0x00000000), "
            f"observed 0x{pc:08X}"
        )

        # Fetch by the observed PC, keep read data constant, then sample outputs.
        dut.instr_data.value = program[pc]
        dut.data_read_data.value = READ_DATA_CONSTANT
        await Timer(1, unit="ns")
        check_halt_outputs(dut, halt_instr, f"after jump edge {edge}")
