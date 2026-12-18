import cocotb
from cocotb.triggers import RisingEdge, Timer
from cocotb.clock import Clock


MASK32 = 0xFFFFFFFF


def _w32(value):
    return value & MASK32


# External instruction memory: RV32I 32-bit words keyed by byte address.
#
#   0x000  li    x1, 1            addi x1,x0,1
#   0x004  li    x2, -1           addi x2,x0,-1
#   0x008  bge   x1, x2, 0x010    probe A: signed(1) >= signed(-1) is TRUE,
#                                 unsigned(1) >= unsigned(0xFFFFFFFF) is FALSE
#   0x00c  pa_fall:  jal x0, 0x014
#   0x010  pa_taken: jal x0, 0x014
#   0x014  li    x3, 6            addi x3,x0,6
#   0x018  li    x4, 4            addi x4,x0,4
#   0x01c  bge   x3, x4, 0x024    probe B: signed(6) >= signed(4) TRUE,
#                                 unsigned(6) >= unsigned(4) TRUE
#   0x020  pb_fall:  jal x0, 0x028
#   0x024  pb_taken: jal x0, 0x028
#   0x028  halt:      jal x0, 0x028
PROGRAM = {
    0x000: 0x00100093,  # li    x1, 1
    0x004: 0xFFF00113,  # li    x2, -1
    0x008: 0x0020D463,  # bge   x1, x2, 0x010   (funct3=101, offset=+8)
    0x00C: 0x0080006F,  # pa_fall:  jal x0, 0x014
    0x010: 0x0040006F,  # pa_taken: jal x0, 0x014
    0x014: 0x00600193,  # li    x3, 6
    0x018: 0x00400213,  # li    x4, 4
    0x01C: 0x0041D463,  # bge   x3, x4, 0x024   (funct3=101, offset=+8)
    0x020: 0x0080006F,  # pb_fall:  jal x0, 0x028
    0x024: 0x0040006F,  # pb_taken: jal x0, 0x028
    0x028: 0x0000006F,  # halt:      jal x0, 0x028
}

PA_TAKEN = 0x010
PA_FALL = 0x00C
PB_TAKEN = 0x024
PB_FALL = 0x020
HALT = 0x028


def _sig_int(sig):
    """Convert a std_logic signal to int; return None if not readable."""
    try:
        return int(sig.value)
    except Exception:
        return None


def _probe(dut):
    # Read exact confirmed internal paths via explicit attribute access so each
    # path is statically visible to the validator.
    return {
        "pc": _sig_int(dut.pc),
        "branch_taken": _sig_int(dut.branch_taken),
        "rs1_data": _sig_int(dut.rs1_data),
        "rs2_data": _sig_int(dut.rs2_data),
        "next_pc": _sig_int(dut.next_pc),
    }


def _hx(v):
    return "None" if v is None else f"0x{v:08X}"


@cocotb.test()
async def test_bge_signed_unsigned_boundary(dut):
    # Causal diagnostic for the hypothesis:
    #   "BGE (funct3=101) is evaluated with the unsigned BGEU test instead of
    #    the signed test."
    #
    # Probe A (bge x1,x2 at 0x008) is the decisive signed/unsigned boundary:
    #   x1 = 1, x2 = -1 (0xFFFFFFFF)
    #     signed:   1 >= -1         -> taken
    #     unsigned: 1 >= 0xFFFFFFFF -> not taken
    # Probe B (bge x3,x4 at 0x01c) is the ordered same-sign control:
    #   x3 = 6, x4 = 4
    #     signed:   6 >= 4 -> taken
    #     unsigned: 6 >= 4 -> taken
    #     (taken by a correct comparator, but NOT by operand-swap/invert)
    #
    # Focal assertion: pcA == pa_taken AND pcB == pb_taken.
    #   - both taken                         -> signed comparison applied at
    #                                          the boundary; hypothesis refuted.
    #   - pcA == pa_fall AND pcB == pb_taken -> cross-sign rejected while
    #                                          ordered same-sign accepted:
    #                                          BGE decoded as unsigned (BGEU).
    #   - both fall through                  -> operand-order swap or inverted
    #                                          comparison, not this hypothesis.

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Drive every public input to a known value; asynchronous active-high reset.
    dut.rst.value = 1
    dut.instr_data.value = _w32(0x0000006F)
    dut.data_read_data.value = _w32(0x00000000)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # After reset the fetch PC is 0x000; present its word before the first edge.
    prev_addr = 0x000
    dut.instr_data.value = _w32(PROGRAM[prev_addr])

    pcA = None
    pcB = None
    diagA = {}
    diagB = {}

    for _ in range(32):
        # Inside the fetch cycle for prev_addr; combinational internals settled.
        # Capture confirmed internal paths for the two BGE probes.
        if prev_addr == 0x008:
            diagA = _probe(dut)
        if prev_addr == 0x01C:
            diagB = _probe(dut)

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        new_addr = int(dut.instr_addr.value)
        if prev_addr == 0x008:
            pcA = new_addr
        if prev_addr == 0x01C:
            pcB = new_addr

        dut.instr_data.value = _w32(PROGRAM.get(new_addr, 0x0000006F))
        prev_addr = new_addr

        if pcA is not None and pcB is not None and new_addr == HALT:
            break

    assert pcA == PA_TAKEN and pcB == PB_TAKEN, (
        "BGE signed/unsigned boundary diagnostic failed.\n"
        f"  expected pcA = {_hx(PA_TAKEN)} (pa_taken) and pcB = {_hx(PB_TAKEN)} (pb_taken)\n"
        f"  observed pcA = {_hx(pcA)}, pcB = {_hx(pcB)}\n"
        f"  probe A internals: {diagA}\n"
        f"  probe B internals: {diagB}\n"
        "  Discriminating signature: pcA == 0x0000000C (pa_fall, NOT taken) "
        "together with pcB == 0x0000024 (pb_taken) confirms BGE is compared as "
        "unsigned(rs1) >= unsigned(rs2) (BGEU) -- the exact cause of "
        "rv32ui-p-bge. If both probes fall through, the cause is an "
        "operand-order swap or an inverted comparison instead."
    )
