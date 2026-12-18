"""Cocotb test for entity `cpu`: sign-preserving `srai` on a negative operand.

Official failure reproduced (rv32ui-p-srai, case 3):

    TEST_IMM_OP(3, srai, 0xffffffffc0000000, 0xffffffff80000000, 1)

Truncated to RV32 this means rs1 = 0x80000000, shamt = 1, and the
destination register must become 0xC0000000.  A right shift that fills
with zeros instead of the sign bit produces 0x40000000 and is rejected
here.

The register file has no public read port, so the architectural result is
observed only through the single `sw` that retires it: the store cycle's
`data_write`, `data_width`, `data_addr` and `data_write_data`, plus the
word finally committed into the external data-memory model.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i

# Focal vector: official rv32ui-p-srai case 3, RV32 truncation.
RS1 = 0x80000000
SHAMT = 1
EXPECTED = 0xC0000000
WRONG_LOGICAL = 0x40000000

# External data-memory layout used by the program.
STORE_ADDR = 0x00000100
SENTINEL = 0xDEADBEEF
WIDTH_WORD = 0x2

RUN_CYCLES = 10


def _mem_read(ram, addr):
    """Asynchronous 32-bit read of the word whose base is addr & 0xFFFFFFFC."""
    return ram.get(addr & 0xFFFFFFFC, 0x00000000)


def _mem_write(ram, addr, width, wdata):
    """Commit one store into the byte lanes selected by addr and width."""
    base = addr & 0xFFFFFFFC
    word = ram.get(base, 0x00000000)
    offset = addr & 0x3
    if width == 0x0:                       # byte
        shift = offset * 8
        word = (word & ~(0xFF << shift)) | ((wdata & 0xFF) << shift)
    elif width == 0x1:                     # halfword
        shift = (offset & 0x2) * 8
        word = (word & ~(0xFFFF << shift)) | ((wdata & 0xFFFF) << shift)
    else:                                  # word
        word = wdata
    ram[base] = word & 0xFFFFFFFF


@cocotb.test()
async def test_srai_preserves_sign_of_negative_operand(dut):
    # Smallest legal RV32I scenario for the failing official case:
    #   x1 = 0x80000000 ; x2 = x1 arithmetic-right-shifted by 1 ; store x2.
    program = assemble_rv32i(
        "lui x1, 0x80000\n"
        "srai x2, x1, 1\n"
        "sw x2, 0x100(x0)\n"
        "halt: jal x0, halt\n"
    )

    rom = {}
    for addr, word in program.items():
        rom[addr & 0xFFFFFFFC] = word & 0xFFFFFFFF

    # Data memory starts with a sentinel so a missing store is visible.
    ram = {STORE_ADDR: SENTINEL}

    # Drive every input port to a known level before observing anything.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # rst is asynchronous and level-sensitive: no rising edge is required.
    await Timer(1, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0x00000000, (
        f"expected instr_addr = 0x00000000 under reset, "
        f"observed 0x{observed_pc:08X}"
    )
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"expected data_write = 0 under reset, observed {observed_write}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    store_count = 0
    store_pc = 0x00000000
    store_addr = 0x00000000
    store_width = 0x0
    store_data = 0x00000000

    for _ in range(RUN_CYCLES):
        # Instruction fetch is asynchronous: answer the current pc.
        pc = int(dut.instr_addr.value)
        instr = rom.get(pc)
        assert instr is not None, (
            f"harness error: pc = 0x{pc:08X} is outside the loaded program"
        )
        dut.instr_data.value = instr
        await Timer(1, unit="ns")

        # Data read is asynchronous: answer the current effective address.
        addr = int(dut.data_addr.value)
        dut.data_read_data.value = _mem_read(ram, addr)
        await Timer(1, unit="ns")

        # Sample the settled outputs of this instruction cycle.
        write = int(dut.data_write.value)
        width = int(dut.data_width.value)
        wdata = int(dut.data_write_data.value)

        if write == 1:
            store_count += 1
            store_pc = pc
            store_addr = addr
            store_width = width
            store_data = wdata

        # The store is committed by the rising edge that ends the cycle.
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if write == 1:
            _mem_write(ram, addr, width, wdata)

    # ---- focal assertions ------------------------------------------------
    assert store_count == 1, (
        f"expected exactly one store transaction in the run, "
        f"observed {store_count}"
    )
    assert store_addr == STORE_ADDR, (
        f"expected store data_addr = 0x{STORE_ADDR:08X}, "
        f"observed 0x{store_addr:08X} at pc = 0x{store_pc:08X}"
    )
    assert store_width == WIDTH_WORD, (
        f"expected data_width = 0x{WIDTH_WORD:X} (word) for sw, "
        f"observed 0x{store_width:X}"
    )
    assert store_data == EXPECTED, (
        f"srai 0x{RS1:08X} by {SHAMT} must produce 0x{EXPECTED:08X}, "
        f"observed 0x{store_data:08X} on data_write_data at "
        f"pc = 0x{store_pc:08X}; 0x{WRONG_LOGICAL:08X} would mean the "
        f"shift filled with zeros instead of the sign bit"
    )
    committed = _mem_read(ram, STORE_ADDR)
    assert committed == EXPECTED, (
        f"expected the word committed at 0x{STORE_ADDR:08X} to be "
        f"0x{EXPECTED:08X}, observed 0x{committed:08X}"
    )
