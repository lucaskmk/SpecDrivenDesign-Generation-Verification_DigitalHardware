import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


OPCODE_OP_FP = 0x53      # OP-FP major opcode
FUNCT7_FMUL = 0x08       # FMUL.S selector
RM_RNE = 0x0             # round to nearest, ties to even

OPERAND_A = 0x40000000   # 2.0
OPERAND_B = 0x40400000   # 3.0
OPERAND_C = 0x3F000000   # 0.5 (non-participating for FMUL)

EXPECTED_PRODUCT = 0x40C00000   # 6.0
SUM_ENCODING = 0x40A00000       # 5.0  (what an add-only path would give)
DIFF_ENCODING = 0xBF800000      # -1.0 (what a subtract path would give)

CLOCK_PERIOD_NS = 10
IDLE_PERIODS_AFTER_DONE = 6


def read_handshake(dut, label):
    """Read (busy, done) and check they are never both 1."""
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert not (busy == 1 and done == 1), (
        f"{label}: busy and done must never both be 1, "
        f"observed busy={busy} done={done}"
    )
    return busy, done


async def next_period(dut):
    """Advance to just after the next rising edge so registered outputs settle."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_fmul_exact_product_decode(dut):
    """OP-FP + FMUL funct7 returns the exact product a*b (6.0), flags clear,
    at the fixed three-cycle latency, ignoring c."""
    # Drive every input to a known value before anything is observed.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.opcode.value = OPCODE_OP_FP
    dut.funct7.value = FUNCT7_FMUL
    dut.rm.value = RM_RNE
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.c.value = OPERAND_C

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, CLOCK_PERIOD_NS, unit="ns").start())

    # Support: asynchronous reset, released away from a clock edge.
    await Timer(1, unit="ns")
    busy, done = read_handshake(dut, "reset asserted")
    assert (busy, done) == (0, 0), (
        f"With rst=1 expected (busy, done) = (0, 0), observed ({busy}, {done})"
    )
    await RisingEdge(dut.clk)
    await Timer(3, unit="ns")
    dut.rst.value = 0

    # Support: one idle period with start low.
    await next_period(dut)
    busy, done = read_handshake(dut, "idle before start")
    assert (busy, done) == (0, 0), (
        f"Idle before start: expected (busy, done) = (0, 0), "
        f"observed ({busy}, {done})"
    )

    # Single-cycle start while idle; inputs stay stable, flush stays low.
    dut.start.value = 1
    await next_period(dut)          # acceptance edge E0
    dut.start.value = 0

    # Three busy periods: E0..E1, E1..E2, E2..E3.
    for index in range(3):
        if index > 0:
            await next_period(dut)
        label = f"busy period {index + 1} of 3"
        busy, done = read_handshake(dut, label)
        assert (busy, done) == (1, 0), (
            f"{label}: expected (busy, done) = (1, 0), "
            f"observed ({busy}, {done})"
        )

    # Done period: E3..E4.
    await next_period(dut)
    busy, done = read_handshake(dut, "done period")
    assert (busy, done) == (0, 1), (
        f"Done period: expected (busy, done) = (0, 1), "
        f"observed ({busy}, {done})"
    )

    result = int(dut.result.value)
    flags = int(dut.flags.value)
    assert result == EXPECTED_PRODUCT, (
        f"FMUL 2.0 * 3.0: expected result 0x{EXPECTED_PRODUCT:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != SUM_ENCODING, (
        f"FMUL result must not be the sum 0x{SUM_ENCODING:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != DIFF_ENCODING, (
        f"FMUL result must not be the difference 0x{DIFF_ENCODING:08X}, "
        f"observed 0x{result:08X}"
    )
    assert flags == 0x00, (
        f"FMUL exact product: expected flags 0x00, observed 0x{flags:02X}"
    )
    assert (flags >> 3) & 0x1 == 0, (
        f"DZ flag bit must be 0, observed flags 0x{flags:02X}"
    )

    # Back to idle after E4, and no second done pulse with start low.
    for index in range(IDLE_PERIODS_AFTER_DONE):
        await next_period(dut)
        label = f"idle period {index + 1} after done"
        busy, done = read_handshake(dut, label)
        assert (busy, done) == (0, 0), (
            f"{label}: expected (busy, done) = (0, 0), "
            f"observed ({busy}, {done})"
        )
