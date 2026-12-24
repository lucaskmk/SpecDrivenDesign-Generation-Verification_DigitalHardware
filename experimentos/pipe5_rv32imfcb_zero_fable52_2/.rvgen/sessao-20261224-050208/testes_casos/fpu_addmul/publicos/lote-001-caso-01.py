import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


OPCODE_OP_FP = 0x53   # OP-FP major opcode
FUNCT7_FADD = 0x00    # FADD.S selector
RM_RNE = 0x0          # round to nearest, ties to even

OPERAND_A = 0x3F800000    # 1.0
OPERAND_B = 0x40000000    # 2.0
OPERAND_C = 0x00000000    # unused third operand
EXPECTED_SUM = 0x40400000  # 3.0, exactly representable
EXPECTED_FLAGS = 0x00


def read_handshake(dut):
    """Return (busy, done) as integers from the public ports."""
    return int(dut.busy.value), int(dut.done.value)


def check_period(dut, label, exp_busy, exp_done):
    """Check busy/done for one clock period and their mutual exclusion."""
    busy, done = read_handshake(dut)
    assert not (busy == 1 and done == 1), (
        f"{label}: busy and done must never both be 1, "
        f"observed (busy, done) = ({busy}, {done})"
    )
    assert (busy, done) == (exp_busy, exp_done), (
        f"{label}: expected (busy, done) = ({exp_busy}, {exp_done}), "
        f"observed ({busy}, {done})"
    )


@cocotb.test()
async def test_fadd_exact_handshake_three_cycle_latency(dut):
    """One exact FADD.S (1.0 + 2.0): busy for 3 periods, done for 1, then idle."""
    # Drive every input to a known value before anything is read.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.opcode.value = OPCODE_OP_FP
    dut.funct7.value = FUNCT7_FADD
    dut.rm.value = RM_RNE
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.c.value = OPERAND_C

    # Single free-running clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous reset pulse (support only): idle while rst = 1.
    await Timer(3, unit="ns")
    check_period(dut, "During reset", 0, 0)
    dut.rst.value = 0

    # One idle period after reset release, start still low.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_period(dut, "Idle after reset release", 0, 0)

    # Present start for a single clock cycle while the unit is idle.
    dut.start.value = 1
    await Timer(1, unit="ns")
    check_period(dut, "Before acceptance edge E0 (start presented)", 0, 0)

    # E0: acceptance edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0  # start was high for exactly one rising edge
    check_period(dut, "Period E0..E1", 1, 0)

    # E1 and E2: two more busy periods, inputs held stable.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_period(dut, "Period E1..E2", 1, 0)

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_period(dut, "Period E2..E3", 1, 0)

    # E3: done period, result and flags are valid here and only here.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_period(dut, "Done period E3..E4", 0, 1)

    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert result == EXPECTED_SUM, (
        f"FADD.S 0x{OPERAND_A:08X} + 0x{OPERAND_B:08X}: expected result "
        f"0x{EXPECTED_SUM:08X}, observed 0x{result:08X}"
    )
    assert flags == EXPECTED_FLAGS, (
        f"FADD.S exact sum: expected flags 0x{EXPECTED_FLAGS:02X}, "
        f"observed 0x{flags:02X}"
    )
    assert (flags >> 3) & 0x1 == 0, (
        f"DZ flag (flags bit 3) expected 0, observed flags 0x{flags:02X}"
    )

    # E4: done is exactly one period long; the unit is idle again.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_period(dut, "Period E4..E5 (idle after done)", 0, 0)

    # Stays idle for a few more cycles with start low.
    for extra in range(5):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        check_period(dut, f"Idle period {extra + 1} after E5", 0, 0)
