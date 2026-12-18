import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


def _reg_number(name):
    """Map a register name to its 5-bit architectural number."""
    n = name.strip().lower()
    if n.startswith("x") and n[1:].isdigit():
        value = int(n[1:])
    elif n == "zero":
        value = 0
    else:
        raise ValueError(f"unsupported register name: {name}")
    if not 0 <= value <= 31:
        raise ValueError(f"register out of range: {name}")
    return value


_BRANCH_FUNCT3 = {
    "beq": 0b000,
    "bne": 0b001,
    "blt": 0b010,
    "bge": 0b011,
    "bltu": 0b100,
    "bgeu": 0b101,
}


def assemble_rv32imcb_zicond_zicsr(mnemonic, rs1=None, rs2=None, rd=None, imm=0):
    """Minimal legal assembler for the encodings this standalone test needs.

    Supports the six RV32I conditional branches (B-type) and JAL (J-type).
    Returns a 32-bit word. Nonzero instruction words are produced here from
    legal fields rather than hand-encoded at the call site.
    """
    m = mnemonic.strip().lower()

    if m in _BRANCH_FUNCT3:
        r1 = _reg_number(rs1) if rs1 is not None else 0
        r2 = _reg_number(rs2) if rs2 is not None else 0
        off = imm
        if off & 1:
            raise ValueError("branch offset must be even (B-type imm[0] == 0)")
        imm12 = (off >> 12) & 0x1
        imm11 = (off >> 11) & 0x1
        imm10_5 = (off >> 5) & 0x3F
        imm4_1 = (off >> 1) & 0xF
        return (
            (imm12 << 31)
            | (imm10_5 << 25)
            | (r2 << 20)
            | (r1 << 15)
            | (_BRANCH_FUNCT3[m] << 12)
            | (imm4_1 << 8)
            | (imm11 << 7)
            | 0x63
        )

    if m == "jal":
        r = _reg_number(rd) if rd is not None else 0
        off = imm
        imm20 = (off >> 20) & 0x1
        imm19_12 = (off >> 12) & 0xFF
        imm11 = (off >> 11) & 0x1
        imm10_1 = (off >> 1) & 0x3FF
        return (
            (imm20 << 31)
            | (imm10_1 << 21)
            | (imm11 << 20)
            | (imm19_12 << 12)
            | (r << 7)
            | 0x6F
        )

    raise ValueError(f"unsupported mnemonic for this test: {mnemonic}")


@cocotb.test()
async def test_taken_conditional_branch_redirects_pc_to_target(dut):
    # Focal causal behavior: a taken conditional branch commits PC <- pc + offset
    # at the rising edge (observed on instr_addr), landing on a target distinct
    # from the sequential successor pc + 4. A branch is not a store, so the
    # public data_write remains 0 throughout the branch cycle.

    # Single clock for the DUT (the entity declares a clk input port).
    clock = Clock(dut.clk, 10, unit="ns")
    # Clock.start() is an endless coroutine that toggles the clock forever.
    # Schedule it as a background task instead of awaiting it here: awaiting an
    # endless coroutine would block this test at its first statement, so none of
    # the assertions below would ever run and the simulation would only end at
    # the stop-time with SimFailure.
    cocotb.start_soon(clock.start())

    # Legal source for the nonzero instruction words (never hand-encode them).
    # beq x0, x0, #0x08 is taken because both source operands read the reset
    # value zero, so no prior architectural state is required.
    branch_word = assemble_rv32imcb_zicond_zicsr("beq", rs1="x0", rs2="x0", imm=0x08)
    # Support word placed at/after the branch target (not separately covered).
    halt_word = assemble_rv32imcb_zicond_zicsr("jal", rd="x0", imm=0)

    # Tiny instruction-memory model addressed by byte. Fetch delivers the word
    # at the 4-byte-aligned base; every relevant address here is 4-byte aligned.
    rom = {0x00: branch_word, 0x08: halt_word}

    def rom_word(addr):
        return rom.get(addr & 0xFFFFFFFC, halt_word)

    # Drive every input port to a known value and assert the asynchronous reset.
    dut.rst.value = 1
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = rom_word(0x00)  # branch word at the reset vector

    await Timer(1, unit="ns")  # asynchronous reset requires no clock edge

    # Reset prerequisites, independently re-witnessed for determinism.
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr = 0x00000000 under rst, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write = 0 under rst, observed {int(dut.data_write.value)}"
    )

    # Deassert reset just after a rising edge so the branch cycle has a clean
    # window before the next (committing) edge.
    await RisingEdge(dut.clk)
    dut.rst.value = 0

    # Branch cycle: the branch word is presented at the reset vector and the
    # combinational datapath has settled within this same cycle.
    await Timer(2, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr = 0x00000000 during the branch cycle, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    # A branch is not a store: the public write control must remain 0.
    assert int(dut.data_write.value) == 0, (
        f"branch is not a store; expected data_write = 0, "
        f"observed {int(dut.data_write.value)}"
    )

    # Exactly one program-counter commit at the rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    target = 0x00000000 + 0x08                 # reset vector + branch offset
    sequential_successor = 0x00000000 + 0x04   # reset vector + 4

    assert observed == target, (
        f"expected taken-branch target 0x{target:08X}, observed 0x{observed:08X}"
    )
    assert observed != sequential_successor, (
        f"taken-branch target 0x{observed:08X} must differ from the sequential "
        f"successor 0x{sequential_successor:08X}"
    )

    # Keep the fetch stream consistent for any later cycle (support only).
    dut.instr_data.value = rom_word(observed)
