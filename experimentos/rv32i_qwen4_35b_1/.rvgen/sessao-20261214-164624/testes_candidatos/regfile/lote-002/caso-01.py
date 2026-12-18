"""Standalone Cocotb module for entity `regfile`.

Single focal case (strategy class T3 + edge case T2(b)):
    A committed write whose target is the zero register (rd_addr = 0x00) is
    ignored.  From the reset-established all-zero baseline exactly one write
    cycle is presented with the write enable asserted, the write target equal
    to the zero register and a non-zero write pattern.  The zero register is
    observed through read port rs1 immediately before that cycle and after it
    has settled, while a second read port held on a non-zero register (x7)
    must be bit-identical across the cycle.

Only declared public ports of `regfile` are used:
    inputs  : clk, rst, rs1_addr, rs2_addr, rd_addr, rd_data, rd_write
    outputs : rs1_data, rs2_data
`regfile` exposes no instruction inputs, therefore no instruction assembler
is needed or used by this module.
"""

import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# Module-local constants and helpers (used only by the single test below).
# ---------------------------------------------------------------------------

SETTLE = 1              # nanoseconds used to let the design settle
ZERO_WORD = 0x00000000  # the only value x0 may ever report
REF_REG = 0x07          # x7 : non-zero register held on the second read port
REF_DATA = 0xA5A5A5A5   # pattern committed to x7 by the support transaction
IGNORED_DATA = 0xFFFFFFFF  # non-zero pattern presented to the zero register


def _hx(value):
    """Render a 32-bit word as hexadecimal for assertion messages."""
    return "0x%08X" % (int(value) & 0xFFFFFFFF)


def _reads(dut):
    """Sample both asynchronous read outputs as Python integers."""
    return int(dut.rs1_data.value), int(dut.rs2_data.value)


async def _rising_edge(dut):
    """Produce exactly one rising edge on clk and let the design settle.

    Reset is never driven by this helper, so a reset transition never shares
    a simulation step with a clock transition.
    """
    dut.clk.value = 0
    await Timer(SETTLE, unit="ns")
    dut.clk.value = 1
    await Timer(SETTLE, unit="ns")   # the rising edge itself
    await Timer(SETTLE, unit="ns")   # post-edge settling


@cocotb.test()
async def test_write_to_zero_register_is_ignored(dut):
    """A committed write targeting x0 changes no register and no output."""

    # -----------------------------------------------------------------------
    # Support path BRP-0: drive every input to a known value, assert the
    # asynchronous reset with the clock idle (no clock transition involved),
    # then deassert it with the clock still idle.  This only re-establishes
    # the already-witnessed reset-to-zero baseline; it is not new coverage.
    # -----------------------------------------------------------------------
    dut.clk.value = 0            # clock idle: no rising edge is generated
    dut.rst.value = 1            # asynchronous, active-high reset asserted
    dut.rs1_addr.value = 0x00    # x0 : the register under test
    dut.rs2_addr.value = REF_REG # x7 : non-zero reference register
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0       # no write intent while reset is asserted

    await Timer(SETTLE, unit="ns")

    r1, r2 = _reads(dut)
    assert r1 == ZERO_WORD and r2 == ZERO_WORD, (
        "expected rs1_data=0x00000000 and rs2_data=0x00000000 on the "
        "reset-established baseline, observed rs1_data=%s and rs2_data=%s"
        % (_hx(r1), _hx(r2)))

    # Deassert reset with the clock idle: no write occurs, all reads stay zero.
    dut.rst.value = 0
    await Timer(SETTLE, unit="ns")

    r1, r2 = _reads(dut)
    assert r1 == ZERO_WORD and r2 == ZERO_WORD, (
        "expected rs1_data=0x00000000 and rs2_data=0x00000000 after reset "
        "was deasserted with the clock idle, observed rs1_data=%s and "
        "rs2_data=%s" % (_hx(r1), _hx(r2)))

    # -----------------------------------------------------------------------
    # Support transaction (witness of liveness, not new coverage): commit a
    # non-zero pattern to one non-zero register with a single rising edge and
    # read it back through the second read port.  This proves that the kind
    # of transition later used for the ignored write is a committing one.
    # -----------------------------------------------------------------------
    dut.rd_addr.value = REF_REG      # x7
    dut.rd_data.value = REF_DATA     # 0xA5A5A5A5, distinct from 0x00000000
    dut.rd_write.value = 1           # enable asserted for this cycle
    await Timer(SETTLE, unit="ns")   # inputs settled, edge not yet applied

    await _rising_edge(dut)

    # Read the committed pattern back through the second read port.
    dut.rd_write.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(SETTLE, unit="ns")

    r1, r2 = _reads(dut)
    assert r2 == REF_DATA, (
        "expected the support commit to be readable as rs2_data=0xA5A5A5A5 "
        "(x7), observed rs2_data=%s" % _hx(r2))
    assert r1 == ZERO_WORD, (
        "expected rs1_data=0x00000000 for x0 after the support commit, "
        "observed rs1_data=%s" % _hx(r1))

    # -----------------------------------------------------------------------
    # Focal cycle: present exactly one write cycle whose target is the zero
    # register, with the write enable asserted and a non-zero write pattern.
    # Read addresses are held constant (rs1 -> x0, rs2 -> x7) so that only
    # the write-port stimulus varies.
    # -----------------------------------------------------------------------
    dut.rd_write.value = 0
    dut.clk.value = 0               # return the clock to its idle level
    await Timer(SETTLE, unit="ns")

    dut.rd_addr.value = 0x00        # x0 : the immune register
    dut.rd_data.value = IGNORED_DATA  # 0xFFFFFFFF, non-zero pattern
    dut.rd_write.value = 1          # enable asserted for this cycle
    await Timer(SETTLE, unit="ns")  # inputs settled, edge NOT yet applied

    # Observation point 1: immediately before the cycle's rising edge.
    r1_before, r2_before = _reads(dut)
    assert r1_before == ZERO_WORD, (
        "expected rs1_data=0x00000000 for x0 before the ignored-write cycle, "
        "observed rs1_data=%s" % _hx(r1_before))
    assert r2_before == REF_DATA, (
        "expected rs2_data=0xA5A5A5A5 for x7 before the ignored-write cycle, "
        "observed rs2_data=%s" % _hx(r2_before))

    # Apply the single rising edge of the focal cycle (rst stays '0').
    dut.clk.value = 1
    await Timer(SETTLE, unit="ns")  # the rising edge itself
    await Timer(SETTLE, unit="ns")  # post-edge settling

    # Observation point 2: after the edge has settled.
    r1_after, r2_after = _reads(dut)
    assert r1_after == ZERO_WORD, (
        "expected rs1_data=0x00000000 for x0 after a committed write with "
        "rd_addr=0x00, rd_write=1 and rd_data=0xFFFFFFFF, observed "
        "rs1_data=%s" % _hx(r1_after))
    assert r2_after == REF_DATA, (
        "expected rs2_data=0xA5A5A5A5 for x7 to be unchanged after the "
        "ignored write, observed rs2_data=%s" % _hx(r2_after))
    assert r1_after == r1_before and r2_after == r2_before, (
        "expected no read output to change across the ignored-write cycle "
        "(rs1 0x00000000 -> 0x00000000 and rs2 0xA5A5A5A5 -> 0xA5A5A5A5), "
        "observed rs1 %s -> %s and rs2 %s -> %s"
        % (_hx(r1_before), _hx(r1_after), _hx(r2_before), _hx(r2_after)))

    # -----------------------------------------------------------------------
    # Leave the DUT in a known state: re-assert the asynchronous reset with
    # the clock held at its level, then park the clock low.
    # -----------------------------------------------------------------------
    dut.rd_write.value = 0
    dut.rst.value = 1
    await Timer(SETTLE, unit="ns")
    dut.clk.value = 0
    await Timer(SETTLE, unit="ns")
