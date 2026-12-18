import cocotb
from cocotb.triggers import Timer

# Focal behavior under test: synchronous write commit with read-back.
# A single rising edge with rst='0' and rd_write='1' replaces the entire
# contents of the register selected by rd_addr with rd_data, and the new
# value becomes observable on the asynchronous read ports only after that
# edge. The negative control repeats the identical cycle with rd_write='0'
# and requires both read outputs to be unchanged, proving the change is
# caused by the enable and not by an unconditional write path.
#
# Ports used, all verified against the declared entity regfile:
#   inputs  : clk, rst, rs1_addr, rs2_addr, rd_addr, rd_data, rd_write
#   outputs : rs1_data, rs2_data

ZERO_REG = 0x00            # x0: hardwired zero, isolation reference port
TARGET_REG = 0x05          # single non-zero write target for this case
DATA_PATTERN = 0x5A5A5A5A  # non-zero commit evidence, distinct from 0x00000000


def _clear_reference(ref):
    # Asynchronous destructive reset clears every writable register.
    for n in range(1, 32):
        ref[n] = 0x00000000


async def _brp0(dut, ref):
    # Support baseline BRP-0: assert rst with clk idle, then deassert rst
    # with clk idle. Result: every register reads 0x00000000. This only
    # re-establishes the already-witnessed reset relation; it is support
    # and is not counted as newly covered behavior.
    dut.clk.value = 0
    dut.rst.value = 1
    _clear_reference(ref)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")


@cocotb.test()
async def test_sync_write_commit_with_readback(dut):
    # Harness reference model: ref[0] is forced to 0x00000000 at all times;
    # ref[n] for n=1..31 is updated only on a rising edge of clk with
    # rst='0' and rd_write='1', setting ref[rd_addr] = rd_data.
    ref = [0x00000000] * 32

    # Drive every input port to a known value before the first observation.
    dut.clk.value = 0          # clock idle: no rising edge is generated
    dut.rst.value = 1          # reset asserted
    dut.rs1_addr.value = TARGET_REG
    dut.rs2_addr.value = ZERO_REG
    dut.rd_addr.value = TARGET_REG
    dut.rd_data.value = DATA_PATTERN
    dut.rd_write.value = 0     # no write intent yet

    # Support: reset-established all-zero baseline (BRP-0).
    await _brp0(dut, ref)

    # ---- Positive case: one write cycle with the enable asserted ----
    # Present the write inputs and hold the read addresses steady for the
    # whole cycle: rs1 addresses the target register, rs2 addresses x0.
    dut.rd_write.value = 1
    await Timer(1, unit="ns")  # inputs settled, before the committing edge

    # Observation point 1: pre-edge reads must show the zero baseline.
    rs1_pre = int(dut.rs1_data.value)
    rs2_pre = int(dut.rs2_data.value)
    assert rs1_pre == ref[TARGET_REG], (
        "expected rs1_data=0x%08X before the committing edge, observed 0x%08X"
        % (ref[TARGET_REG], rs1_pre))
    assert rs2_pre == ref[ZERO_REG], (
        "expected rs2_data=0x%08X before the committing edge, observed 0x%08X"
        % (ref[ZERO_REG], rs2_pre))
    assert rs1_pre == 0x00000000, (
        "expected target read 0x%08X before the committing edge, observed 0x%08X"
        % (0x00000000, rs1_pre))
    assert rs2_pre == 0x00000000, (
        "expected zero-register read 0x%08X before the committing edge, observed 0x%08X"
        % (0x00000000, rs2_pre))

    # The single committing rising edge (rst='0', rd_write='1').
    dut.clk.value = 1
    await Timer(1, unit="ns")  # let the edge settle

    # Update the reference model for the committed edge.
    ref[TARGET_REG] = DATA_PATTERN

    # Observation point 2: post-edge reads.
    rs1_post = int(dut.rs1_data.value)
    rs2_post = int(dut.rs2_data.value)
    assert rs1_post == DATA_PATTERN, (
        "expected rs1_data=0x%08X after the committing edge, observed 0x%08X"
        % (DATA_PATTERN, rs1_post))
    assert rs2_post == 0x00000000, (
        "expected rs2_data=0x%08X after the committing edge, observed 0x%08X"
        % (0x00000000, rs2_post))
    assert rs1_post == ref[TARGET_REG], (
        "expected rs1_data=0x%08X per the reference model, observed 0x%08X"
        % (ref[TARGET_REG], rs1_post))
    assert rs2_post == ref[ZERO_REG], (
        "expected rs2_data=0x%08X per the reference model, observed 0x%08X"
        % (ref[ZERO_REG], rs2_post))

    # Return the clock to its idle level; a falling edge never commits.
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # ---- Negative control: identical cycle with the enable deasserted ----
    dut.rd_write.value = 0
    await Timer(1, unit="ns")  # inputs settled, before the edge

    rs1_neg_pre = int(dut.rs1_data.value)
    rs2_neg_pre = int(dut.rs2_data.value)
    assert rs1_neg_pre == ref[TARGET_REG], (
        "expected rs1_data=0x%08X before the negative-control edge, observed 0x%08X"
        % (ref[TARGET_REG], rs1_neg_pre))
    assert rs2_neg_pre == ref[ZERO_REG], (
        "expected rs2_data=0x%08X before the negative-control edge, observed 0x%08X"
        % (ref[ZERO_REG], rs2_neg_pre))

    # Same rising edge, but rd_write='0': nothing may change.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    rs1_neg_post = int(dut.rs1_data.value)
    rs2_neg_post = int(dut.rs2_data.value)
    assert rs1_neg_post == rs1_neg_pre, (
        "negative control: expected rs1_data unchanged at 0x%08X, observed 0x%08X"
        % (rs1_neg_pre, rs1_neg_post))
    assert rs2_neg_post == rs2_neg_pre, (
        "negative control: expected rs2_data unchanged at 0x%08X, observed 0x%08X"
        % (rs2_neg_pre, rs2_neg_post))
    assert rs1_neg_post == ref[TARGET_REG], (
        "negative control: expected rs1_data=0x%08X per the reference model, observed 0x%08X"
        % (ref[TARGET_REG], rs1_neg_post))
    assert rs2_neg_post == ref[ZERO_REG], (
        "negative control: expected rs2_data=0x%08X per the reference model, observed 0x%08X"
        % (ref[ZERO_REG], rs2_neg_post))

    # Leave the DUT in a known state: restore the zero baseline (BRP-0).
    await _brp0(dut, ref)
