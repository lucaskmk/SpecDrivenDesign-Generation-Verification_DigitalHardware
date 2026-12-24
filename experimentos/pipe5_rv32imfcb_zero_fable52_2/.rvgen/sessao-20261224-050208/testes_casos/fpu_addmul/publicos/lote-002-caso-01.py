import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


OPCODE_OP_FP = 0x53      # OP-FP major opcode
FUNCT7_FSUB = 0x04       # FSUB.S selector
RM_RNE = 0x0             # round to nearest, ties to even

OPERAND_A = 0x40000000   # 2.0
OPERAND_B = 0x40400000   # 3.0
OPERAND_C = 0x3F000000   # 0.5, harmless non-participating operand

EXPECTED_DIFF = 0xBF800000   # 2.0 - 3.0 = -1.0 (normative FSUB row)
ADD_ONLY_SUM = 0x40A00000    # 2.0 + 3.0 = 5.0 (what an add-only unit returns)
EXPECTED_FLAGS = 0x00


def read_handshake(dut):
    """Return (busy, done) as integers from the public ports."""
    return int(dut.busy.value), int(dut.done.value)


def check_handshake(dut, expected, label):
    """Check busy/done against the timing table and mutual exclusion."""
    observed = read_handshake(dut)
    assert observed != (1, 1), (
        f"{label}: busy and done must never both be 1, observed {observed}"
    )
    assert observed == expected, (
        f"{label}: expected (busy, done) = {expected}, observed {observed}"
    )


async def next_period(dut):
    """Advance to just after the next rising clock edge."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_fsub_selector_exact_negative_difference(dut):
    """FSUB.S funct7 selector yields exact a - b = -1.0 with all flags clear."""
    # The chosen operands must distinguish subtraction from addition.
    assert EXPECTED_DIFF != ADD_ONLY_SUM, (
        f"Stimulus invalid: difference 0x{EXPECTED_DIFF:08X} equals "
        f"sum 0x{ADD_ONLY_SUM:08X}"
    )
    assert (EXPECTED_DIFF & 0x7FFFFFFF) != 0x00000000, (
        f"Stimulus invalid: difference 0x{EXPECTED_DIFF:08X} is a zero"
    )

    # Drive every input to a known value before anything is observed.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.opcode.value = OPCODE_OP_FP
    dut.funct7.value = FUNCT7_FSUB
    dut.rm.value = RM_RNE
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.c.value = OPERAND_C

    # Single clock for this DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset pulse, released away from a clock edge.
    await Timer(3, unit="ns")
    check_handshake(dut, (0, 0), "during reset")
    dut.rst.value = 0

    # Support: one idle period with start low.
    await next_period(dut)
    check_handshake(dut, (0, 0), "idle period before E0")

    # Single one-cycle start while idle; inputs stay stable afterwards.
    dut.start.value = 1

    # E0: acceptance.
    await next_period(dut)
    check_handshake(dut, (1, 0), "period E0-E1")
    dut.start.value = 0

    # E1 and E2: still busy.
    await next_period(dut)
    check_handshake(dut, (1, 0), "period E1-E2")
    await next_period(dut)
    check_handshake(dut, (1, 0), "period E2-E3")

    # E3: done period, result and flags valid and stable.
    await next_period(dut)
    check_handshake(dut, (0, 1), "done period E3-E4")

    for label in ("early in done period", "late in done period"):
        result = int(dut.result.value)
        flags = int(dut.flags.value)
        assert result != ADD_ONLY_SUM, (
            f"{label}: result 0x{result:08X} is the sum 0x{ADD_ONLY_SUM:08X}; "
            f"FSUB.S selector expected difference 0x{EXPECTED_DIFF:08X}"
        )
        assert result == EXPECTED_DIFF, (
            f"{label}: expected result 0x{EXPECTED_DIFF:08X}, "
            f"observed 0x{result:08X}"
        )
        assert ((flags >> 3) & 0x1) == 0, (
            f"{label}: expected flags bit 3 (DZ) = 0, observed flags 0x{flags:02X}"
        )
        assert flags == EXPECTED_FLAGS, (
            f"{label}: expected flags 0x{EXPECTED_FLAGS:02X}, "
            f"observed 0x{flags:02X}"
        )
        if label == "early in done period":
            await Timer(7, unit="ns")
            check_handshake(dut, (0, 1), "done period E3-E4 (late sample)")

    # E4: back to idle with start low.
    await next_period(dut)
    check_handshake(dut, (0, 0), "period E4-E5")
    assert int(dut.start.value) == 0, (
        f"expected start = 0 after the done period, observed {int(dut.start.value)}"
    )

    # E5 with no new start: the unit stays idle, no second done pulse.
    await next_period(dut)
    check_handshake(dut, (0, 0), "period after E5")
