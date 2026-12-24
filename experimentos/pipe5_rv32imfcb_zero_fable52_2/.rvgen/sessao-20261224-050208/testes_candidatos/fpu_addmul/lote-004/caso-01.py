import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


OPCODE_FMADD = 0x43  # FMADD.S major opcode
FUNCT7_ZERO = 0x00
RM_RNE = 0x0

OPERAND_A = 0x40000000  # 2.0
OPERAND_B = 0x40400000  # 3.0
OPERAND_C = 0x3F000000  # 0.5

EXPECTED_FMADD = 0x40D00000  # 2.0 * 3.0 + 0.5 = 6.5 (exact)
PLAIN_PRODUCT = 0x40C00000  # 2.0 * 3.0 = 6.0
PLAIN_SUM = 0x40A00000  # 2.0 + 3.0 = 5.0
PLAIN_DIFFERENCE = 0xBF800000  # 2.0 - 3.0 = -1.0
PRODUCT_MINUS_C = 0x40B00000  # 2.0 * 3.0 - 0.5 = 5.5


def read_handshake(dut):
    """Return (busy, done) as integers from the public ports."""
    return int(dut.busy.value), int(dut.done.value)


def check_handshake(dut, expected, label):
    """Compare (busy, done) with the timing table entry for this period."""
    observed = read_handshake(dut)
    assert observed != (1, 1), (
        f"{label}: busy and done must never both be 1, observed {observed}"
    )
    assert observed == expected, (
        f"{label}: expected (busy, done) = {expected}, observed {observed}"
    )


@cocotb.test()
async def test_fmadd_exact_fused_sum(dut):
    """FMADD.S opcode returns the exact a*b + c with all flags clear."""
    # Known values on every input before anything is read.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.opcode.value = OPCODE_FMADD
    dut.funct7.value = FUNCT7_ZERO
    dut.rm.value = RM_RNE
    dut.a.value = OPERAND_A
    dut.b.value = OPERAND_B
    dut.c.value = OPERAND_C

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset, released away from a clock edge.
    await Timer(1, unit="ns")
    check_handshake(dut, (0, 0), "during reset")
    await RisingEdge(dut.clk)
    await Timer(3, unit="ns")
    check_handshake(dut, (0, 0), "during reset after a clock edge")
    dut.rst.value = 0
    await Timer(1, unit="ns")
    check_handshake(dut, (0, 0), "after reset release")

    # Support: one idle period with start low.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake(dut, (0, 0), "idle period before start")

    # Present a single one-cycle start while idle (sampled at E0).
    dut.start.value = 1
    await Timer(1, unit="ns")
    check_handshake(dut, (0, 0), "idle period with start high before E0")

    # E0: acceptance. Inputs stay stable, start is released.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake(dut, (1, 0), "period E0 to E1")
    dut.start.value = 0

    # E1 and E2: still busy.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake(dut, (1, 0), "period E1 to E2")

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake(dut, (1, 0), "period E2 to E3")

    # E3: done period, result and flags are valid here only.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake(dut, (0, 1), "done period E3 to E4")

    result = int(dut.result.value)
    flags = int(dut.flags.value)

    assert result == EXPECTED_FMADD, (
        f"FMADD result: expected 0x{EXPECTED_FMADD:08X} (a*b + c), "
        f"observed 0x{result:08X}"
    )
    assert result != PLAIN_PRODUCT, (
        f"FMADD result equals the plain product 0x{PLAIN_PRODUCT:08X}; "
        f"operand c did not participate, observed 0x{result:08X}"
    )
    assert result != PLAIN_SUM, (
        f"FMADD result equals the plain sum a+b 0x{PLAIN_SUM:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != PLAIN_DIFFERENCE, (
        f"FMADD result equals the difference a-b 0x{PLAIN_DIFFERENCE:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != PRODUCT_MINUS_C, (
        f"FMADD result equals a*b - c 0x{PRODUCT_MINUS_C:08X}, "
        f"observed 0x{result:08X}"
    )
    assert flags == 0x00, (
        f"FMADD flags: expected 0x00 (all five clear), observed 0x{flags:02X}"
    )
    assert (flags >> 3) & 0x1 == 0, (
        f"FMADD DZ flag: expected 0, observed 1 (flags 0x{flags:02X})"
    )

    # Result and flags stay stable for the whole done period.
    await Timer(6, unit="ns")
    check_handshake(dut, (0, 1), "late in done period E3 to E4")
    late_result = int(dut.result.value)
    late_flags = int(dut.flags.value)
    assert late_result == EXPECTED_FMADD, (
        f"FMADD result late in done period: expected 0x{EXPECTED_FMADD:08X}, "
        f"observed 0x{late_result:08X}"
    )
    assert late_flags == 0x00, (
        f"FMADD flags late in done period: expected 0x00, "
        f"observed 0x{late_flags:02X}"
    )

    # E4: back to idle; no second done pulse in the following idle periods.
    for cycle in range(6):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        check_handshake(dut, (0, 0), f"idle period {cycle} after E4")
