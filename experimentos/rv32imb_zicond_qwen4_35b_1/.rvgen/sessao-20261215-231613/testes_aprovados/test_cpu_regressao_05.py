import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

# =============================================================================
# Instruction encoding helpers (RV32IMB_Zicond)
# =============================================================================

OPCODE_LOAD   = 0x03
OPCODE_STORE  = 0x23
OPCODE_BRANCH = 0x63
OPCODE_OP_IMM = 0x13
OPCODE_OP     = 0x33
OPCODE_LUI    = 0x37
OPCODE_AUIPC  = 0x17
OPCODE_JAL    = 0x6F
OPCODE_JALR   = 0x67


def encode_i_type(funct3, rs1, rd, imm, opcode):
    """Encode an I-type instruction. The CPU sign-extends the 12-bit immediate."""
    imm12 = imm & 0xFFF
    return (imm12 << 20) | ((rs1 & 0x1F) << 15) | ((funct3 & 0x7) << 12) | \
           ((rd & 0x1F) << 7) | opcode


def encode_s_type(funct3, rs2, rs1, imm, opcode):
    """Encode an S-type instruction."""
    imm12 = imm & 0xFFF
    return (((imm12 >> 5) & 0x7F) << 25) | ((rs2 & 0x1F) << 20) | \
           ((rs1 & 0x1F) << 15) | ((funct3 & 0x7) << 12) | \
           ((imm12 & 0x1F) << 7) | opcode


def encode_u_type(rd, imm, opcode):
    """Encode a U-type instruction. imm is the full 32-bit value (lower 12 bits zero)."""
    return (imm & 0xFFFFF000) | ((rd & 0x1F) << 7) | opcode


def encode_j_type(rd, imm, opcode):
    """Encode a J-type instruction. imm must be even."""
    imm21 = imm & 0x1FFFFF
    return (((imm21 >> 20) & 0x1) << 31) | (((imm21 >> 1) & 0x3FF) << 21) | \
           (((imm21 >> 11) & 0x1) << 20) | (((imm21 >> 12) & 0xFF) << 12) | \
           ((rd & 0x1F) << 7) | opcode


# Convenience encoders
def addi(rd, rs1, imm):
    """ADDI rd, rs1, imm  (opcode=0x13, funct3=0x000)"""
    return encode_i_type(0x0, rs1, rd, imm & 0xFFF, OPCODE_OP_IMM)


def ori(rd, rs1, imm):
    """ORI rd, rs1, imm  (opcode=0x13, funct3=0x110)"""
    return encode_i_type(0x6, rs1, rd, imm & 0xFFF, OPCODE_OP_IMM)


def jal(rd, imm):
    """JAL rd, imm  (opcode=0x6F)"""
    return encode_j_type(rd, imm & 0x1FFFFF, OPCODE_JAL)


def jalr(rd, rs1, imm):
    """JALR rd, rs1, imm  (opcode=0x67, funct3=0x000)"""
    return encode_i_type(0x0, rs1, rd, imm & 0xFFF, OPCODE_JALR)


def sw(rs2, rs1, imm):
    """SW rs2, imm(rs1)  (opcode=0x23, funct3=0x010)"""
    return encode_s_type(0x2, rs2, rs1, imm, OPCODE_STORE)


def sb(rs2, rs1, imm):
    """SB rs2, imm(rs1)  (opcode=0x23, funct3=0x000)"""
    return encode_s_type(0x0, rs2, rs1, imm, OPCODE_STORE)


def sh(rs2, rs1, imm):
    """SH rs2, imm(rs1)  (opcode=0x23, funct3=0x001)"""
    return encode_s_type(0x1, rs2, rs1, imm, OPCODE_STORE)


def lui(rd, imm):
    """LUI rd, imm  (opcode=0x37; imm is the full 32-bit value, lower 12 bits zero)"""
    return encode_u_type(rd, imm, OPCODE_LUI)


# =============================================================================
# Memory model helpers
# =============================================================================

def rom_lookup(rom, addr):
    """Look up an instruction word in the ROM. Returns 0x00000000 if not found."""
    return rom.get(addr & 0xFFFFFFFC, 0) & 0xFFFFFFFF


# =============================================================================
# Single free-running clock
# =============================================================================
#
# Only ONE Clock task may ever drive dut.clk.  Starting a new Clock inside
# every test would create several drivers and several edge schedules on the
# same signal, so a rising edge could land inside any observation window.
#
# The guard below must NOT rely on the stored task reference alone: a task
# created with cocotb.start_soon can finish (be cancelled by the harness at the
# end of a test, or raise) while the module-level reference is still held.  If
# that happens the free-running clock silently stops, every later test hangs on
# RisingEdge, and the harness reports "simulation ended prematurely ... is your
# clock running?".  Therefore the clock is (re)started whenever the previous
# task is no longer running, which keeps exactly one live driver for the whole
# simulation.

_clock_task = None


def start_clock_once(dut):
    """Start (or restart) the single free-running clock on dut.clk."""
    global _clock_task
    if _clock_task is None or _clock_task.done():
        _clock_task = cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())


# =============================================================================
# Test harness
# =============================================================================

async def apply_reset(dut, rom=None):
    """Assert asynchronous active-high reset for several clock cycles, then
    deassert.  Sets instr_data to ROM[0x00000000] (or 0x00000000) before
    deassertion so the correct instruction is available when execution resumes.

    Reset is deasserted exactly 1 ns after a rising edge, so the next rising
    edge is a full clock period away: no edge can occur between deassertion
    and the caller's first observation, and the first RisingEdge the caller
    waits for executes the instruction at PC=0x00000000.
    """
    start_clock_once(dut)

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    # Wait for several rising edges to ensure reset is properly applied
    for _ in range(3):
        await RisingEdge(dut.clk)
    # Set instr_data for address 0x00000000 while reset is still asserted
    if rom is not None:
        dut.instr_data.value = rom_lookup(rom, 0x00000000)
    else:
        dut.instr_data.value = 0
    await Timer(1, unit="ns")
    # Deassert reset safely between rising edges
    dut.rst.value = 0
    # Return; caller will wait for the next rising edge


async def deassert_reset_quietly(dut):
    """Deassert asynchronous reset at a deterministic point of the clock cycle
    (1 ns after a rising edge) and leave the caller at that same simulation
    time, so registered outputs can be inspected without any rising edge in
    between."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0


# =============================================================================
# Tests
# =============================================================================

@cocotb.test()
async def test_pc_reset_forces_zero(dut):
    """Test for exact failure evidence: PC signal declaration error.

    The VHDL syntax error was in the PC signal declaration
    (src/cpu.vhd:37).  This test verifies that after asynchronous reset,
    instr_addr = 0x00000000, that data_write = 0 during reset, and that
    the PC advances correctly on clock edges.
    """
    start_clock_once(dut)

    rom = {
        0x00000000: addi(1, 0, 5),     # ADDI x1, x0, 5   -> 0x00500093
        0x00000004: addi(2, 1, 3),     # ADDI x2, x1, 3   -> 0x00308113
        0x00000008: jal(0, 0),         # JAL x0, 0 (halt) -> 0x0000006F
    }

    # --- Assert reset (asynchronous, no clock edge required) ---
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    await Timer(20, unit="ns")

    # During reset: instr_addr must be 0x00000000
    addr = int(dut.instr_addr.value)
    assert addr == 0x00000000, \
        f"Expected instr_addr=0x00000000 during reset, got 0x{addr:08X}"

    # During reset: data_write must be 0
    dw = int(dut.data_write.value)
    assert dw == 0, \
        f"Expected data_write=0 during reset, got {dw}"

    # --- Deassert reset at a deterministic point (no rising edge nearby) ---
    await deassert_reset_quietly(dut)

    # After reset deassertion, before any clock edge: instr_addr still 0x00000000
    addr = int(dut.instr_addr.value)
    assert addr == 0x00000000, \
        f"Expected instr_addr=0x00000000 after reset deassertion, got 0x{addr:08X}"

    # Provide the first instruction
    dut.instr_data.value = rom_lookup(rom, 0x00000000)
    dut.data_read_data.value = 0

    # --- First rising edge: execute ADDI x1, x0, 5 at PC=0x00000000 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000004, \
        f"Expected instr_addr=0x00000004 after first edge, got 0x{addr:08X}"

    # Provide next instruction
    dut.instr_data.value = rom_lookup(rom, addr)

    # --- Second rising edge: execute ADDI x2, x1, 3 at PC=0x00000004 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000008, \
        f"Expected instr_addr=0x00000008 after second edge, got 0x{addr:08X}"

    # Provide halt instruction
    dut.instr_data.value = rom_lookup(rom, addr)

    # --- Third rising edge: execute JAL x0, 0 (halt) at PC=0x00000008 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After halt: instr_addr should still be 0x00000008
    addr = int(dut.instr_addr.value)
    assert addr == 0x00000008, \
        f"Expected instr_addr=0x00000008 after halt, got 0x{addr:08X}"


@cocotb.test()
async def test_pc_sequential_advance(dut):
    """Edge case: PC advances by exactly 4 for each sequential instruction.

    Runs a sequence of six distinct sequential instructions and verifies
    that instr_addr increments by 4 after each rising edge, then halts.
    """
    start_clock_once(dut)

    rom = {
        0x00000000: addi(1, 0, 1),     # ADDI x1, x0, 1
        0x00000004: addi(2, 1, 2),     # ADDI x2, x1, 2
        0x00000008: addi(3, 2, 3),     # ADDI x3, x2, 3
        0x0000000C: addi(4, 3, 4),     # ADDI x4, x3, 4
        0x00000010: addi(5, 4, 5),     # ADDI x5, x4, 5
        0x00000014: jal(0, 0),         # JAL x0, 0 (halt)
    }

    await apply_reset(dut, rom)

    # Expected instr_addr after each rising edge
    expected_addrs = [
        0x00000004,  # after ADDI x1 at PC=0x00000000
        0x00000008,  # after ADDI x2 at PC=0x00000004
        0x0000000C,  # after ADDI x3 at PC=0x00000008
        0x00000010,  # after ADDI x4 at PC=0x0000000C
        0x00000014,  # after ADDI x5 at PC=0x00000010
        0x00000014,  # after JAL x0,0 (halt) at PC=0x00000014
    ]

    for i, expected_addr in enumerate(expected_addrs):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        addr = int(dut.instr_addr.value)
        assert addr == expected_addr, \
            f"Cycle {i+1}: expected instr_addr=0x{expected_addr:08X}, " \
            f"got 0x{addr:08X}"

        # Provide next instruction (except after the final halt)
        if i < len(expected_addrs) - 1:
            dut.instr_data.value = rom_lookup(rom, addr)


@cocotb.test()
async def test_pc_jal_target(dut):
    """Edge case: JAL sets PC to pc + J, distinct from pc + 4.

    JAL x1, 16 at PC=0x00000000 must land on 0x00000010, not 0x00000004.
    The target differs from pc+4 and from every other candidate address.
    """
    start_clock_once(dut)

    rom = {
        0x00000000: jal(1, 16),        # JAL x1, 16 -> target 0x00000010
        0x00000004: addi(0, 0, 0),     # skipped
        0x00000008: addi(0, 0, 0),     # skipped
        0x0000000C: addi(0, 0, 0),     # skipped
        0x00000010: jal(0, 0),         # halt
    }

    await apply_reset(dut, rom)

    # --- First edge: execute JAL x1, 16 at PC=0x00000000 ---
    # Expected: PC -> 0x00000010 (pc + 16), NOT 0x00000004 (pc + 4)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000010, \
        f"Expected JAL target=0x00000010, got 0x{addr:08X}"

    # Provide halt instruction at the target address
    dut.instr_data.value = rom_lookup(rom, addr)

    # --- Second edge: execute JAL x0, 0 (halt) at PC=0x00000010 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000010, \
        f"Expected halt PC=0x00000010, got 0x{addr:08X}"


@cocotb.test()
async def test_pc_jalr_target(dut):
    """Edge case: JALR sets PC to (rs1 + I) & 0xFFFFFFFE (bit 0 cleared).

    Uses an odd rs1 value (0x00002001) to verify that bit 0 is
    unconditionally cleared on the JALR path.  The target 0x00002000
    differs from pc+4 and from the JAL target.
    """
    start_clock_once(dut)

    # LUI x1, 0x00002000  -> x1 = 0x00002000
    # ADDI x1, x1, 1      -> x1 = 0x00002001 (odd!)
    # JALR x0, x1, 0      -> target = (0x00002001 + 0) & 0xFFFFFFFE = 0x00002000
    rom = {
        0x00000000: lui(1, 0x00002000),
        0x00000004: addi(1, 1, 1),
        0x00000008: jalr(0, 1, 0),
        0x00002000: jal(0, 0),         # halt
    }

    await apply_reset(dut, rom)

    # --- Cycle 1: LUI at PC=0x00000000 -> PC=0x00000004 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000004, \
        f"Expected PC=0x00000004 after LUI, got 0x{addr:08X}"

    # --- Cycle 2: ADDI at PC=0x00000004 -> PC=0x00000008 ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000008, \
        f"Expected PC=0x00000008 after ADDI, got 0x{addr:08X}"

    # --- Cycle 3: JALR at PC=0x00000008 -> PC=0x00002000 (bit 0 cleared) ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00002000, \
        f"Expected JALR target=0x00002000 (bit 0 cleared from 0x00002001), " \
        f"got 0x{addr:08X}"

    # --- Cycle 4: halt at PC=0x00002000 ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00002000, \
        f"Expected halt PC=0x00002000, got 0x{addr:08X}"


@cocotb.test()
async def test_pc_halt_loop(dut):
    """Edge case: JAL x0, 0 keeps instr_addr constant across edges.

    After jumping to a JAL x0, 0 instruction, instr_addr must never change
    across 10 consecutive rising edges.  This is the validator's stop condition.
    """
    start_clock_once(dut)

    rom = {
        0x00000000: addi(1, 0, 1),     # ADDI x1, x0, 1
        0x00000004: jal(0, 8),         # JAL x0, 8 -> jump to 0x0000000C
        0x00000008: addi(0, 0, 0),     # skipped
        0x0000000C: jal(0, 0),         # JAL x0, 0 (halt)
    }

    await apply_reset(dut, rom)

    # --- Cycle 1: ADDI at PC=0x00000000 -> PC=0x00000004 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000004, \
        f"Expected PC=0x00000004, got 0x{addr:08X}"

    # --- Cycle 2: JAL x0, 8 at PC=0x00000004 -> PC=0x0000000C ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x0000000C, \
        f"Expected JAL target=0x0000000C, got 0x{addr:08X}"

    # --- Cycles 3-12: halt at PC=0x0000000C, instr_addr must stay constant ---
    dut.instr_data.value = rom_lookup(rom, addr)

    for i in range(10):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        addr = int(dut.instr_addr.value)
        assert addr == 0x0000000C, \
            f"Halt cycle {i+1}: expected instr_addr=0x0000000C, " \
            f"got 0x{addr:08X}"

        # Keep providing the halt instruction
        dut.instr_data.value = rom_lookup(rom, addr)


@cocotb.test()
async def test_reset_store_data_write_zero(dut):
    """Edge case: data_write = 0 during reset even with store at address 0.

    Places store instructions (SW, SB, SH) at address 0x00000000, asserts
    reset without a clock edge, and verifies that data_write = 0.  This
    tests the reset qualification (AND NOT rst) of the public data_write
    output, which distinguishes it from an unqualified pass-through of
    load_store.data_write.
    """
    start_clock_once(dut)

    # --- SW at address 0x00000000 during reset ---
    dut.rst.value = 1
    dut.instr_data.value = sw(1, 0, 0)   # SW x1, 0(x0) -> 0x00102023
    dut.data_read_data.value = 0
    await Timer(20, unit="ns")

    dw = int(dut.data_write.value)
    assert dw == 0, \
        f"Expected data_write=0 during reset with SW at address 0x00000000, " \
        f"got {dw}"

    # --- SB at address 0x00000000 during reset ---
    dut.instr_data.value = sb(1, 0, 0)   # SB x1, 0(x0) -> 0x00100023
    await Timer(10, unit="ns")

    dw = int(dut.data_write.value)
    assert dw == 0, \
        f"Expected data_write=0 during reset with SB at address 0x00000000, " \
        f"got {dw}"

    # --- SH at address 0x00000000 during reset ---
    dut.instr_data.value = sh(1, 0, 0)   # SH x1, 0(x0) -> 0x00101023
    await Timer(10, unit="ns")

    dw = int(dut.data_write.value)
    assert dw == 0, \
        f"Expected data_write=0 during reset with SH at address 0x00000000, " \
        f"got {dw}"

    # --- Deassert reset at a deterministic point (no rising edge nearby) and
    #     verify instr_addr is still 0x00000000 ---
    await deassert_reset_quietly(dut)

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000000, \
        f"Expected instr_addr=0x00000000 after reset deassertion, " \
        f"got 0x{addr:08X}"


@cocotb.test()
async def test_pc_wrap(dut):
    """Edge case: PC wraps from 0xFFFFFFFC to 0x00000000.

    Sets up a program that jumps to 0xFFFFFFFC via JALR, executes a
    sequential instruction (NOP) there, and verifies that the PC wraps
    to 0x00000000 on the next rising edge.
    """
    start_clock_once(dut)

    # LUI x1, 0xFFFFF000   -> x1 = 0xFFFFF000
    # ORI x1, x1, 0xFFC    -> x1 = 0xFFFFF000 | 0xFFFFFFFC = 0xFFFFFFFC
    #   (0xFFC sign-extends to 0xFFFFFFFC because bit 11 is set)
    # JALR x0, x1, 0       -> target = (0xFFFFFFFC + 0) & 0xFFFFFFFE = 0xFFFFFFFC
    # NOP at 0xFFFFFFFC    -> sequential, PC wraps to 0x00000000
    rom = {
        0x00000000: lui(1, 0xFFFFF000),
        0x00000004: ori(1, 1, 0xFFC),
        0x00000008: jalr(0, 1, 0),
        0xFFFFFFFC: addi(0, 0, 0),     # NOP at wrap address
    }

    await apply_reset(dut, rom)

    # --- Cycle 1: LUI at PC=0x00000000 -> PC=0x00000004 ---
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000004, \
        f"Expected PC=0x00000004 after LUI, got 0x{addr:08X}"

    # --- Cycle 2: ORI at PC=0x00000004 -> PC=0x00000008 ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000008, \
        f"Expected PC=0x00000008 after ORI, got 0x{addr:08X}"

    # --- Cycle 3: JALR at PC=0x00000008 -> PC=0xFFFFFFFC ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0xFFFFFFFC, \
        f"Expected JALR target=0xFFFFFFFC, got 0x{addr:08X}"

    # --- Cycle 4: NOP at PC=0xFFFFFFFC -> PC wraps to 0x00000000 ---
    dut.instr_data.value = rom_lookup(rom, addr)
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    addr = int(dut.instr_addr.value)
    assert addr == 0x00000000, \
        f"Expected PC wrap from 0xFFFFFFFC to 0x00000000, got 0x{addr:08X}"

    # Assert reset to stop the CPU (it would re-execute from 0x00000000)
    dut.rst.value = 1
    await Timer(1, unit="ns")
