"""Integration regression for the cpu component.

The reported failure was a VHDL analysis/elaboration failure involving
dependency port connections. Cocotb cannot run until that failure is fixed;
successful elaboration is therefore a prerequisite for this regression.
The programs exercise the affected decode, forwarding, divider, and
sequential-PC integration through the public CPU ports.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def addi(rd, rs1, imm):
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (rd << 7) | 0x13


def lui(rd, imm20):
    return (imm20 << 12) | (rd << 7) | 0x37


def op(rd, rs1, rs2, funct3, funct7=0x00):
    return (
        (funct7 << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (funct3 << 12)
        | (rd << 7)
        | 0x33
    )


def lw(rd, rs1, offset):
    return (
        ((offset & 0xFFF) << 20)
        | (rs1 << 15)
        | (0x2 << 12)
        | (rd << 7)
        | 0x03
    )


def sw(rs2, rs1, offset):
    imm = offset & 0xFFF
    return (
        ((imm >> 5) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (0x2 << 12)
        | ((imm & 0x1F) << 7)
        | 0x23
    )


def jalr(rd, rs1, offset=0x0):
    return (
        ((offset & 0xFFF) << 20)
        | (rs1 << 15)
        | (rd << 7)
        | 0x67
    )


def program(*instructions):
    """Encode (instruction, byte length) pairs into a byte-addressed ROM."""
    rom = {}
    address = 0
    for instruction, length in instructions:
        for i in range(length):
            rom[address + i] = (instruction >> (8 * i)) & 0xFF
        address += length
    return rom


def word(memory, address):
    return sum(memory.get(address + i, 0x00) << (8 * i) for i in range(4))


def put_word(memory, address, value):
    for i in range(4):
        memory[address + i] = (value >> (8 * i)) & 0xFF


def format_transactions(transactions):
    return [
        (f"0x{address:08X}", f"0x{width:X}", f"0x{value:08X}")
        for address, width, value in transactions
    ]


class ExternalMemory:
    def __init__(self, dut):
        self.dut = dut
        self.rom = {}
        self.ram = {}
        self.transactions = []

    async def respond(self):
        while True:
            pc = int(self.dut.instr_addr.value)
            assert (pc & 0x1) == 0, (
                f"expected halfword-aligned instr_addr, observed 0x{pc:08X}"
            )
            # Unmapped instruction memory contains repeated C.J 0.
            instruction = sum(
                self.rom.get(
                    pc + i, 0x01 if ((pc + i) & 0x1) == 0 else 0xA0
                )
                << (8 * i)
                for i in range(4)
            )
            self.dut.instr_data.value = instruction
            address = int(self.dut.data_addr.value)
            self.dut.data_read_data.value = word(self.ram, address & 0xFFFFFFFC)
            await Timer(1, unit="ns")

    async def capture_stores(self):
        while True:
            await RisingEdge(self.dut.clk)
            if int(self.dut.rst.value) == 0 and int(self.dut.data_write.value):
                address = int(self.dut.data_addr.value)
                width = int(self.dut.data_width.value)
                value = int(self.dut.data_write_data.value)
                assert width in (0x0, 0x1, 0x2), (
                    f"expected store width 0x0, 0x1, or 0x2; observed 0x{width:X}"
                )
                self.transactions.append((address, width, value))
                for i in range(1 << width):
                    self.ram[address + i] = (value >> (8 * i)) & 0xFF


async def run_case(dut, bus, name, rom, expected, initial_words=()):
    await FallingEdge(dut.clk)
    dut.rst.value = 1
    await Timer(2, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    observed_write = int(dut.data_write.value)
    assert observed_pc == 0x00000000, (
        f"{name}: expected reset PC 0x00000000, observed 0x{observed_pc:08X}"
    )
    assert observed_write == 0, (
        f"{name}: expected reset data_write 0, observed {observed_write}"
    )

    bus.rom = rom
    bus.ram = {}
    bus.transactions = []
    for address, value in initial_words:
        put_word(bus.ram, address, value)

    dut.rst.value = 0
    for _ in range(800):
        await RisingEdge(dut.clk)
        await Timer(2, unit="ns")
        observed = bus.transactions
        assert observed == expected[: len(observed)], (
            f"{name}: expected transaction prefix "
            f"{format_transactions(expected[:len(observed)])}, observed "
            f"{format_transactions(observed)}"
        )
        if len(observed) == len(expected):
            break
    else:
        assert False, (
            f"{name}: expected {format_transactions(expected)}, observed "
            f"{format_transactions(bus.transactions)} before timeout"
        )

    # Allow speculative or incorrectly repeated stores to become visible.
    for _ in range(12):
        await RisingEdge(dut.clk)
        await Timer(2, unit="ns")
    assert bus.transactions == expected, (
        f"{name}: expected {format_transactions(expected)}, observed "
        f"{format_transactions(bus.transactions)}"
    )


@cocotb.test()
async def dependency_integration_and_related_edges(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    await Timer(2, unit="ns")
    bus = ExternalMemory(dut)
    cocotb.start_soon(bus.respond())
    cocotb.start_soon(bus.capture_stores())

    # Decode and forward both divider operands; consume its result once.
    await run_case(
        dut,
        bus,
        "dependency integration",
        program(
            (addi(0x1, 0x0, 0x15), 4),
            (addi(0x2, 0x0, 0x07), 4),
            (op(0x3, 0x1, 0x2, 0x4, 0x01), 4),  # DIV
            (op(0x4, 0x3, 0x2, 0x0), 4),        # ADD
            (sw(0x3, 0x0, 0x100), 4),
            (sw(0x4, 0x0, 0x104), 4),
            (0x0000006F, 4),
        ),
        [(0x00000100, 0x2, 0x00000003),
         (0x00000104, 0x2, 0x0000000A)],
    )

    # Competing producers, both source operands, and suppression of x0 writes.
    await run_case(
        dut,
        bus,
        "forwarding priority and x0",
        program(
            (addi(0x1, 0x0, 0x03), 4),
            (addi(0x1, 0x1, 0x04), 4),
            (op(0x2, 0x1, 0x1, 0x0), 4),
            (sw(0x2, 0x0, 0x100), 4),
            (addi(0x0, 0x2, 0x09), 4),
            (op(0x3, 0x0, 0x2, 0x0), 4),
            (sw(0x3, 0x0, 0x104), 4),
            (0x0000006F, 4),
        ),
        [(0x00000100, 0x2, 0x0000000E),
         (0x00000104, 0x2, 0x0000000E)],
    )

    # Load-use dependencies on a memory base and on store data.
    await run_case(
        dut,
        bus,
        "load-use forwarding",
        program(
            (lw(0x1, 0x0, 0x180), 4),
            (lw(0x2, 0x1, 0x000), 4),
            (sw(0x2, 0x0, 0x100), 4),
            (lw(0x3, 0x0, 0x184), 4),
            (sw(0x3, 0x0, 0x104), 4),
            (0x0000006F, 4),
        ),
        [(0x00000100, 0x2, 0x12345678),
         (0x00000104, 0x2, 0x12345678)],
        initial_words=((0x00000180, 0x00000184),
                       (0x00000184, 0x12345678)),
    )

    # Consecutive iterative operations: signed overflow and division by zero.
    await run_case(
        dut,
        bus,
        "divider special cases",
        program(
            (lui(0x1, 0x80000), 4),
            (addi(0x2, 0x0, -1), 4),
            (op(0x3, 0x1, 0x2, 0x4, 0x01), 4),  # DIV
            (op(0x4, 0x1, 0x2, 0x6, 0x01), 4),  # REM
            (op(0x5, 0x1, 0x0, 0x5, 0x01), 4),  # DIVU
            (op(0x6, 0x1, 0x0, 0x7, 0x01), 4),  # REMU
            (sw(0x3, 0x0, 0x100), 4),
            (sw(0x4, 0x0, 0x104), 4),
            (sw(0x5, 0x0, 0x108), 4),
            (sw(0x6, 0x0, 0x10C), 4),
            (0x0000006F, 4),
        ),
        [(0x00000100, 0x2, 0x80000000),
         (0x00000104, 0x2, 0x00000000),
         (0x00000108, 0x2, 0xFFFFFFFF),
         (0x0000010C, 0x2, 0x80000000)],
    )

    # A 32-bit instruction at PC 0x2, then JALR to a target at PC 0xE.
    await run_case(
        dut,
        bus,
        "mixed length sequential PC",
        program(
            (0x0001, 2),                        # C.NOP at 0x0
            (addi(0xA, 0x0, 0x0F), 4),         # PC 0x2
            (jalr(0x5, 0xA), 4),               # PC 0x6; link 0xA
            (sw(0x0, 0x0, 0x104), 4),         # Wrong path
            (sw(0x5, 0x0, 0x100), 4),         # PC 0xE
            (0x0000006F, 4),
        ),
        [(0x00000100, 0x2, 0x0000000A)],
    )

    # C.JALR must preserve target bit 1 and write PC+2 to x1.
    await run_case(
        dut,
        bus,
        "compressed jalr link",
        program(
            (addi(0xA, 0x0, 0x0B), 4),
            (0x9502, 2),                        # C.JALR x10 at 0x4
            (sw(0x0, 0x0, 0x104), 4),         # Wrong path
            (sw(0x1, 0x0, 0x100), 4),         # Target 0xA
            (0x0000006F, 4),
        ),
        [(0x00000100, 0x2, 0x00000006)],
    )
