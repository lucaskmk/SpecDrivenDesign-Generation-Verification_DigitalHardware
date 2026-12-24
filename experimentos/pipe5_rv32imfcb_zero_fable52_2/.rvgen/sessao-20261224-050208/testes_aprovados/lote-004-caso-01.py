import inspect

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


NOP_COUNT = 32          # compressed no-operations in the image (addresses 0x00..0x3E)
OBSERVED_EDGES = 16     # observed rising edges (fetch address reaches 0x20)
RESET_ADDRESS = 0x00000000
CONST_READ_DATA = 0x00000000


def build_image(program):
    """Turn {pc: word} into a byte-addressed little-endian image."""
    image = {}
    for pc in sorted(program):
        word = int(program[pc]) & 0xFFFFFFFF
        is_32bit = (word & 0x3) == 0x3
        # A 16-bit instruction occupies two bytes; if the assembler returned a
        # fetch-window word with upper bits populated, keep all four bytes
        # (later entries overwrite them consistently).
        size = 4 if (is_32bit or (word >> 16) != 0) else 2
        for i in range(size):
            image[pc + i] = (word >> (8 * i)) & 0xFF
    return image


def fetch_word(image, addr):
    """Four consecutive little-endian image bytes; unmapped bytes read zero."""
    word = 0
    for i in range(4):
        word |= image.get((addr + i) & 0xFFFFFFFF, 0x00) << (8 * i)
    return word


def half_word(image, addr):
    return image.get(addr, 0x00) | (image.get(addr + 1, 0x00) << 8)


def read_resolved_addr(dut, context):
    text = str(dut.instr_addr.value)
    assert all(ch in "01" for ch in text), (
        f"{context}: instr_addr expected fully resolved (only 0/1), observed {text}"
    )
    return int(text, 2)


def check_data_write_low(dut, context):
    text = str(dut.data_write.value)
    assert text == "0", (
        f"{context}: data_write expected resolved 0, observed {text}"
    )


@cocotb.test()
async def test_compressed_nops_advance_fetch_address_by_two(dut):
    """Straight-line 16-bit c.nop instructions advance instr_addr by 2 per rising edge."""
    program = assemble_rv32imfcb_zicond_zicsr(
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "c.nop\n"
        "halt: c.j halt"
    )
    image = build_image(program)

    # ---- Fixture sanity on the assembled image -------------------------------
    last_window_addr = RESET_ADDRESS + 2 * OBSERVED_EDGES
    nop_run_end = RESET_ADDRESS + 2 * NOP_COUNT  # first address after the c.nop run
    assert last_window_addr + 4 <= nop_run_end, (
        f"fixture: observed window end 0x{last_window_addr:08X} must stay inside "
        f"the c.nop run ending at 0x{nop_run_end:08X}"
    )
    first_half = half_word(image, RESET_ADDRESS)
    assert first_half != 0x0000, (
        f"fixture: c.nop halfword expected non-zero, observed 0x{first_half:04X}"
    )
    for addr in range(RESET_ADDRESS, nop_run_end, 2):
        half = half_word(image, addr)
        assert (half & 0x3) != 0x3, (
            f"fixture: instruction at 0x{addr:08X} expected 16-bit "
            f"(low bits != 0x3), observed halfword 0x{half:04X}"
        )
        assert half == first_half, (
            f"fixture: halfword at 0x{addr:08X} expected c.nop 0x{first_half:04X}, "
            f"observed 0x{half:04X}"
        )

    # ---- Asynchronous reset, no clock edge -----------------------------------
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = fetch_word(image, RESET_ADDRESS)
    dut.data_read_data.value = CONST_READ_DATA
    await Timer(1, unit="ns")

    addr = read_resolved_addr(dut, "during reset")
    assert addr == RESET_ADDRESS, (
        f"during reset: instr_addr expected 0x{RESET_ADDRESS:08X}, observed 0x{addr:08X}"
    )
    check_data_write_low(dut, "during reset")

    # ---- Reset release, before the first active edge -------------------------
    dut.rst.value = 0
    await Timer(1, unit="ns")

    addr = read_resolved_addr(dut, "after reset release, before first edge")
    assert addr == RESET_ADDRESS, (
        f"after reset release, before first edge: instr_addr expected "
        f"0x{RESET_ADDRESS:08X}, observed 0x{addr:08X}"
    )
    check_data_write_low(dut, "after reset release, before first edge")
    dut.instr_data.value = fetch_word(image, addr)

    # ---- Single clock; first rising edge occurs half a period from now -------
    clock = Clock(dut.clk, 10, unit="ns")
    started = clock.start(start_high=False)
    if inspect.iscoroutine(started):
        cocotb.start_soon(started)

    prev_addr = addr
    for edge in range(1, OBSERVED_EDGES + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        context = f"period after rising edge {edge}"

        addr = read_resolved_addr(dut, context)
        expected = (prev_addr + 2) & 0xFFFFFFFF
        assert addr == expected, (
            f"{context}: instr_addr expected 0x{expected:08X} "
            f"(previous 0x{prev_addr:08X} + 2), observed 0x{addr:08X}"
        )
        assert (addr & 0x1) == 0x0, (
            f"{context}: instr_addr bit 0 expected 0, observed 1 "
            f"(instr_addr 0x{addr:08X})"
        )
        expected_bit1 = edge & 0x1
        observed_bit1 = (addr >> 1) & 0x1
        assert observed_bit1 == expected_bit1, (
            f"{context}: instr_addr bit 1 expected {expected_bit1}, "
            f"observed {observed_bit1} (instr_addr 0x{addr:08X})"
        )
        assert addr + 4 <= nop_run_end, (
            f"{context}: instr_addr 0x{addr:08X} expected inside the c.nop run "
            f"ending at 0x{nop_run_end:08X}"
        )
        check_data_write_low(dut, context)

        # Fetch model: answer the presented address for this period.
        dut.instr_data.value = fetch_word(image, addr)
        prev_addr = addr
