"""Standalone Cocotb test for the `regfile` entity.

Focal (new) behavior
--------------------
With ``rst='0'``, a rising edge of ``clk`` taken while ``rd_write='0'``
commits no state change: the value presented on ``rd_data`` at that edge is
not observed, and a value committed by an earlier edge remains readable
through both asynchronous read ports.

Support prefix (reused only as support, not new coverage)
---------------------------------------------------------
Asynchronous reset assertion -> reset release -> one committed rising-edge
write into a non-zero register.  These segments merely establish a known,
deterministic architectural state for the focal observation.

All evidence is taken exclusively at declared public ports.  The component
has no RV32I instruction inputs, so no instruction encoding helper is needed
in this module.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

# ---------------------------------------------------------------------------
# Local constants and helpers
# ---------------------------------------------------------------------------
CLK_PERIOD_NS = 10       # fixed clock period used by this test
SETTLE_NS = 1            # settle delay after every stimulus change

TARGET_REG = 0x0C        # representative non-zero register (x12)
BYSTANDER_REG = 0x1F     # second legal register, checked as an untouched peer

COMMITTED_VALUE = 0x0C0C0C0C   # value stored by the support write edge
IGNORED_VALUE_A = 0xFFFFFFFF   # defined value driven while rd_write='0'
IGNORED_VALUE_B = 0xDEADBEEF   # second defined value driven while rd_write='0'


def hx(value):
    """Render a 32-bit integer as a hexadecimal literal for messages."""
    return "0x%08X" % (int(value) & 0xFFFFFFFF)


async def settle():
    """Wait for combinational read paths to stabilize (no clock edge)."""
    await Timer(SETTLE_NS, unit="ns")


@cocotb.test()
async def test_rd_write_low_edge_commits_no_state_change(dut):
    """A rising clk edge with rst='0' and rd_write='0' changes no register."""

    # -----------------------------------------------------------------------
    # Initialize every input port to a known, fully defined value.
    # -----------------------------------------------------------------------
    clock = Clock(dut.clk, CLK_PERIOD_NS, unit="ns")
    cocotb.start_soon(clock.start(start_high=False))

    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Support segment 1: asynchronous reset assertion (level-sensitive).
    await settle()

    # Support segment 2: reset release leaves the all-zero state readable.
    dut.rst.value = 0
    dut.rs1_addr.value = TARGET_REG
    dut.rs2_addr.value = TARGET_REG
    await settle()

    released = int(dut.rs1_data.value)
    assert released == 0x00000000, (
        "precondition: expected rs1_data=0x00000000 after reset release, "
        "observed rs1_data=%s" % hx(released)
    )

    # Support segment 3: one committed rising-edge write into x12.
    dut.rd_addr.value = TARGET_REG
    dut.rd_write.value = 1
    dut.rd_data.value = COMMITTED_VALUE
    await settle()
    await RisingEdge(dut.clk)
    await Timer(SETTLE_NS, unit="ns")

    # Precondition of the focal case: the committed value is readable and is
    # different from every value that will be presented while rd_write='0'.
    dut.rs1_addr.value = TARGET_REG
    dut.rs2_addr.value = TARGET_REG
    await settle()
    committed = int(dut.rs1_data.value)
    assert committed == COMMITTED_VALUE, (
        "precondition: expected rs1_data=%s after the committed write edge, "
        "observed rs1_data=%s" % (hx(COMMITTED_VALUE), hx(committed))
    )

    # -----------------------------------------------------------------------
    # Focal case, edge 1: rising edge taken with rd_write='0'.
    # rd_data carries a defined value that must not be observed.
    # -----------------------------------------------------------------------
    dut.rd_write.value = 0
    dut.rd_data.value = IGNORED_VALUE_A
    dut.rd_addr.value = BYSTANDER_REG
    await settle()

    pre_rs1 = int(dut.rs1_data.value)
    pre_rs2 = int(dut.rs2_data.value)
    assert pre_rs1 == COMMITTED_VALUE, (
        "expected rs1_data=%s before the rd_write=0 edge, observed rs1_data=%s"
        % (hx(COMMITTED_VALUE), hx(pre_rs1))
    )
    assert pre_rs2 == COMMITTED_VALUE, (
        "expected rs2_data=%s before the rd_write=0 edge, observed rs2_data=%s"
        % (hx(COMMITTED_VALUE), hx(pre_rs2))
    )

    await RisingEdge(dut.clk)
    await Timer(SETTLE_NS, unit="ns")

    post_rs1 = int(dut.rs1_data.value)
    post_rs2 = int(dut.rs2_data.value)
    assert post_rs1 == COMMITTED_VALUE, (
        "expected rs1_data=%s after a rising edge with rd_write=0, "
        "observed rs1_data=%s" % (hx(COMMITTED_VALUE), hx(post_rs1))
    )
    assert post_rs2 == COMMITTED_VALUE, (
        "expected rs2_data=%s after a rising edge with rd_write=0, "
        "observed rs2_data=%s" % (hx(COMMITTED_VALUE), hx(post_rs2))
    )
    assert post_rs1 != IGNORED_VALUE_A, (
        "rs1_data must never show the unobserved rd_data value %s, "
        "observed rs1_data=%s" % (hx(IGNORED_VALUE_A), hx(post_rs1))
    )
    assert post_rs2 != IGNORED_VALUE_A, (
        "rs2_data must never show the unobserved rd_data value %s, "
        "observed rs2_data=%s" % (hx(IGNORED_VALUE_A), hx(post_rs2))
    )

    # -----------------------------------------------------------------------
    # Focal case, edge 2: a second inactive-write edge with a different
    # defined rd_data and different address activity; rd_write stays '0'.
    # -----------------------------------------------------------------------
    dut.rd_data.value = IGNORED_VALUE_B
    dut.rd_addr.value = TARGET_REG
    dut.rs1_addr.value = BYSTANDER_REG
    dut.rs2_addr.value = TARGET_REG
    await settle()

    bystander_before = int(dut.rs1_data.value)
    assert bystander_before == 0x00000000, (
        "expected the untouched register x%X to read 0x00000000 before the "
        "second rd_write=0 edge, observed rs1_data=%s"
        % (BYSTANDER_REG, hx(bystander_before))
    )

    await RisingEdge(dut.clk)
    await Timer(SETTLE_NS, unit="ns")

    bystander_after = int(dut.rs1_data.value)
    rs2_mid = int(dut.rs2_data.value)
    assert bystander_after == 0x00000000, (
        "expected the untouched register x%X to still read 0x00000000 after "
        "the second rd_write=0 edge, observed rs1_data=%s"
        % (BYSTANDER_REG, hx(bystander_after))
    )
    assert bystander_after != IGNORED_VALUE_B, (
        "rs1_data must never show the unobserved rd_data value %s, "
        "observed rs1_data=%s" % (hx(IGNORED_VALUE_B), hx(bystander_after))
    )
    assert rs2_mid == COMMITTED_VALUE, (
        "expected rs2_data=%s after the second rd_write=0 edge, "
        "observed rs2_data=%s" % (hx(COMMITTED_VALUE), hx(rs2_mid))
    )

    # -----------------------------------------------------------------------
    # Final asynchronous observation: no committed edge occurs between the
    # previous edge and this read; both ports select the target register.
    # -----------------------------------------------------------------------
    dut.rs1_addr.value = TARGET_REG
    dut.rs2_addr.value = TARGET_REG
    await settle()

    final_rs1 = int(dut.rs1_data.value)
    final_rs2 = int(dut.rs2_data.value)
    assert final_rs1 == COMMITTED_VALUE, (
        "expected rs1_data=%s to persist across inactive-write edges, "
        "observed rs1_data=%s" % (hx(COMMITTED_VALUE), hx(final_rs1))
    )
    assert final_rs2 == COMMITTED_VALUE, (
        "expected rs2_data=%s to persist across inactive-write edges, "
        "observed rs2_data=%s" % (hx(COMMITTED_VALUE), hx(final_rs2))
    )
    assert final_rs1 != IGNORED_VALUE_A and final_rs1 != IGNORED_VALUE_B, (
        "rs1_data must never show a value driven while rd_write=0 "
        "(%s or %s), observed rs1_data=%s"
        % (hx(IGNORED_VALUE_A), hx(IGNORED_VALUE_B), hx(final_rs1))
    )
    assert final_rs2 != IGNORED_VALUE_A and final_rs2 != IGNORED_VALUE_B, (
        "rs2_data must never show a value driven while rd_write=0 "
        "(%s or %s), observed rs2_data=%s"
        % (hx(IGNORED_VALUE_A), hx(IGNORED_VALUE_B), hx(final_rs2))
    )
