import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


OBSERVED_EDGES = 8      # observed window ends at 0x00000020, inside the NOP run
DATA_READ_CONSTANT = 0x00000000


def _fetch_word(program, addr):
    """Instruction word for a fetch address; unmapped addresses read as zero."""
    return program.get(addr & 0xFFFFFFFF, 0x00000000) & 0xFFFFFFFF


def _is_resolved(text):
    return len(text) > 0 and all(ch in "01" for ch in text)


def _read_instr_addr(dut, where):
    """Return instr_addr as an int after checking it is fully resolved and even."""
    text = str(dut.instr_addr.value)
    assert _is_resolved(text), (
        f"instr_addr {where}: expected a fully resolved 0/1 vector, observed {text}"
    )
    addr = int(dut.instr_addr.value)
    assert (addr & 0x1) == 0x0, (
        f"instr_addr bit 0 {where}: expected 0x0, observed 0x{addr & 0x1:X} "
        f"(instr_addr = 0x{addr:08X})"
    )
    return addr


def _check_data_write_low(dut, where):
    text = str(dut.data_write.value)
    assert text == "0", (
        f"data_write {where}: expected 0 (no store in the program), observed {text}"
    )


@cocotb.test()
async def test_sequential_fetch_advances_by_four_after_reset_release(dut):
    """After reset release, instr_addr starts at 0 and advances by 4 per rising edge
    through straight-line 32-bit NOPs, while data_write stays 0."""
    # 16 straight-line 32-bit no-operation instructions, then a 32-bit halt loop.
    program = assemble_rv32imfcb_zicond_zicsr('addi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\ndone: jal x0, done')

    # Fixture sanity: the observed window contains only mapped 32-bit instructions.
    for i in range(OBSERVED_EDGES + 4):
        pc = 4 * i
        assert pc in program, (
            f"fixture: expected an assembled instruction at 0x{pc:08X}, found none"
        )
        low = program[pc] & 0x3
        assert low == 0x3, (
            f"fixture: expected a 32-bit instruction (low bits 0x3) at 0x{pc:08X}, "
            f"observed low bits 0x{low:X}"
        )

    # Drive every input to a known value; clock held low, reset asserted.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = _fetch_word(program, 0x00000000)
    dut.data_read_data.value = DATA_READ_CONSTANT

    # Asynchronous reset: only simulation time passes, no clock edge.
    await Timer(1, unit="ns")

    addr = _read_instr_addr(dut, "during asynchronous reset")
    assert addr == 0x00000000, (
        f"instr_addr during asynchronous reset: expected 0x00000000, "
        f"observed 0x{addr:08X}"
    )
    _check_data_write_low(dut, "during asynchronous reset")

    # Release reset with the clock still low (no active edge yet).
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # First period after reset release, before any active edge has taken effect.
    addr = _read_instr_addr(dut, "after reset release, before the first rising edge")
    assert addr == 0x00000000, (
        f"instr_addr after reset release before any rising edge: "
        f"expected 0x00000000, observed 0x{addr:08X}"
    )
    _check_data_write_low(dut, "after reset release, before the first rising edge")
    dut.instr_data.value = _fetch_word(program, addr)

    # Single clock for the DUT; it starts low so the first rising edge is a clean
    # active edge with rst = 0.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    prev_addr = addr
    for edge in range(1, OBSERVED_EDGES + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        where = f"in the period after rising edge {edge}"
        addr = _read_instr_addr(dut, where)
        expected = (prev_addr + 4) & 0xFFFFFFFF
        assert addr == expected, (
            f"instr_addr {where}: expected 0x{expected:08X} "
            f"(previous 0x{prev_addr:08X} plus 0x4), observed 0x{addr:08X}"
        )
        _check_data_write_low(dut, where)

        # Asynchronous ROM response for the address presented in this period.
        dut.instr_data.value = _fetch_word(program, addr)
        prev_addr = addr

    final_expected = 4 * OBSERVED_EDGES
    assert prev_addr == final_expected, (
        f"instr_addr at the end of the observed window: expected "
        f"0x{final_expected:08X}, observed 0x{prev_addr:08X}"
    )
