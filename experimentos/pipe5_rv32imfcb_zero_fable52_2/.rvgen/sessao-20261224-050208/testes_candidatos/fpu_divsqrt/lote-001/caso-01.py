import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

# Focal request: FDIV.S, finite nonzero dividend / zero divisor (row D6).
DIVIDEND = 0x3F800000  # +1.0, positive normal
DIVISOR = 0x00000000  # +0.0
RM_RNE = 0x0

# Decoy values driven after the acceptance edge (all legal encodings).
DECOY_A = 0xC1100000  # -9.0
DECOY_B = 0x40000000  # +2.0
DECOY_RM = 0x3  # RUP
DECOY_IS_SQRT = 1

EXPECTED_RESULT = 0x7F800000  # +infinity: sign = a(31) xor b(31) = 0
EXPECTED_FLAGS = 0x08  # NV & DZ & OF & UF & NX = 01000 (DZ only)

MAX_PERIODS = 40
IDLE_PERIODS_AFTER_DONE = 5


@cocotb.test()
async def test_fpu_divsqrt_div_by_zero_special_handshake(dut):
    """One finite-nonzero / zero division is accepted while idle and completes
    with special-case latency, a single done pulse, +inf and DZ only."""
    # Drive every input to a known value before any read; reset asserted.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.rm.value = RM_RNE
    dut.a.value = DIVIDEND
    dut.b.value = DIVISOR

    # Single free-running clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset pulse, held across one rising edge.
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert (busy, done) == (0, 0), (
        f"During reset expected busy=0 done=0, observed busy={busy} done={done}"
    )

    # Release reset between edges and present the single division request.
    dut.rst.value = 0
    dut.flush.value = 0
    dut.is_sqrt.value = 0
    dut.rm.value = RM_RNE
    dut.a.value = DIVIDEND
    dut.b.value = DIVISOR
    dut.start.value = 1

    # Acceptance edge E0: first rising edge with rst=0, start=1, unit idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert start and overwrite the captured inputs with decoys.
    dut.start.value = 0
    dut.is_sqrt.value = DECOY_IS_SQRT
    dut.rm.value = DECOY_RM
    dut.a.value = DECOY_A
    dut.b.value = DECOY_B

    # Sample each clock period after E0 (period k is the interval (E(k-1), Ek]).
    trace = []
    latency = None
    for period in range(1, MAX_PERIODS + 1):
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        trace.append((busy, done))
        assert not (busy == 1 and done == 1), (
            f"Period {period}: expected busy and done never both 1, "
            f"observed busy={busy} done={done}"
        )
        if done == 1:
            latency = period
            result = int(dut.result.value)
            flags = int(dut.flags.value)
            assert result == EXPECTED_RESULT, (
                f"At done expected result=0x{EXPECTED_RESULT:08X}, "
                f"observed result=0x{result:08X}"
            )
            assert flags == EXPECTED_FLAGS, (
                f"At done expected flags=0x{EXPECTED_FLAGS:02X} (DZ only), "
                f"observed flags=0x{flags:02X}"
            )
            break
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert latency is not None, (
        f"Expected done=1 within {MAX_PERIODS} periods after acceptance, "
        f"observed none; (busy, done) trace={trace}"
    )
    assert latency in (1, 2), (
        f"Expected special-case latency N of 1 or 2, observed N={latency}; "
        f"(busy, done) trace={trace}"
    )

    # Periods before the done period must show busy=1, done=0
    # (none exist when N = 1, so busy is never asserted in that case).
    for index in range(latency - 1):
        pre_busy, pre_done = trace[index]
        assert (pre_busy, pre_done) == (1, 0), (
            f"Period {index + 1} before done expected busy=1 done=0, "
            f"observed busy={pre_busy} done={pre_done}"
        )
    done_busy, done_done = trace[latency - 1]
    assert (done_busy, done_done) == (0, 1), (
        f"Done period expected busy=0 done=1, "
        f"observed busy={done_busy} done={done_done}"
    )

    # After the done period the unit must be idle while start stays low:
    # done lasts exactly one period and busy never reappears.
    for extra in range(1, IDLE_PERIODS_AFTER_DONE + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert (busy, done) == (0, 0), (
            f"Period {latency + extra} after done expected busy=0 done=0, "
            f"observed busy={busy} done={done}"
        )
