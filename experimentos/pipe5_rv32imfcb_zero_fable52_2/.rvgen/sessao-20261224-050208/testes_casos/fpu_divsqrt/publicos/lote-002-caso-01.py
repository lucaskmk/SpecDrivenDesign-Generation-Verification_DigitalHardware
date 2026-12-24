import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


# Focal operation: FDIV.S 1.0 / 2.0 under RNE -> exactly 0.5, no flags.
OPERAND_A = 0x3F800000  # +1.0
OPERAND_B = 0x40000000  # +2.0
RM_RNE = 0x0
EXPECTED_RESULT = 0x3F000000  # +0.5
EXPECTED_FLAGS = 0x00

# Legal decoy values driven after the acceptance edge.
DECOY_A = 0x40400000  # +3.0
DECOY_B = 0x40A00000  # +5.0
DECOY_RM = 0x3  # RUP
DECOY_IS_SQRT = 1

LATENCY_MIN = 24
LATENCY_MAX = 34
DONE_TIMEOUT_EDGES = 40
IDLE_PERIODS_AFTER_DONE = 6


def sample_handshake(dut):
    """Read busy and done as integers in the current clock period."""
    return int(dut.busy.value), int(dut.done.value)


@cocotb.test()
async def test_fpu_divsqrt_exact_quotient_numeric_latency(dut):
    """FDIV.S 1.0 / 2.0 (RNE): numeric latency, single done pulse, exact 0.5."""
    # Drive every input to a known value before any read.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.rm.value = RM_RNE
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000

    # Single free-running clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous reset pulse, held across one rising edge.
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy, done = sample_handshake(dut)
    assert (busy, done) == (0, 0), (
        f"During reset expected busy=0x0 done=0x0, observed busy={busy:#x} done={done:#x}"
    )

    # Release reset and present the request for the next rising edge (E0).
    dut.rst.value = 0
    dut.flush.value = 0
    dut.is_sqrt.value = 0
    dut.rm.value = RM_RNE
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.start.value = 1

    await RisingEdge(dut.clk)  # acceptance edge E0
    await Timer(1, unit="ns")

    # Start only for the acceptance edge; overwrite captured inputs with decoys.
    dut.start.value = 0
    dut.a.value = DECOY_A
    dut.b.value = DECOY_B
    dut.rm.value = DECOY_RM
    dut.is_sqrt.value = DECOY_IS_SQRT

    # Sample period k = interval (E(k-1), Ek]; done must appear in period N.
    latency = None
    for period in range(1, DONE_TIMEOUT_EDGES + 1):
        busy, done = sample_handshake(dut)
        assert not (busy == 1 and done == 1), (
            f"Period {period}: expected busy and done never both 0x1, "
            f"observed busy={busy:#x} done={done:#x}"
        )
        if done == 1:
            latency = period
            break
        assert busy == 1, (
            f"Period {period} (before done): expected busy=0x1 done=0x0, "
            f"observed busy={busy:#x} done={done:#x}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert latency is not None, (
        f"Expected done=0x1 within {DONE_TIMEOUT_EDGES} edges after acceptance, "
        f"observed no done pulse"
    )
    assert LATENCY_MIN <= latency <= LATENCY_MAX, (
        f"Expected numeric latency N within {LATENCY_MIN}..{LATENCY_MAX}, "
        f"observed N={latency}"
    )

    # Result and flags are valid only in the done period.
    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert result == EXPECTED_RESULT, (
        f"1.0 / 2.0 at done: expected result=0x{EXPECTED_RESULT:08X}, "
        f"observed result=0x{result:08X}"
    )
    assert flags == EXPECTED_FLAGS, (
        f"1.0 / 2.0 at done: expected flags=0x{EXPECTED_FLAGS:02X}, "
        f"observed flags=0x{flags:02X}"
    )

    # Done lasts exactly one period, then the unit stays idle with start low.
    for idle_period in range(1, IDLE_PERIODS_AFTER_DONE + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy, done = sample_handshake(dut)
        assert (busy, done) == (0, 0), (
            f"Period {idle_period} after done: expected busy=0x0 done=0x0, "
            f"observed busy={busy:#x} done={done:#x}"
        )
