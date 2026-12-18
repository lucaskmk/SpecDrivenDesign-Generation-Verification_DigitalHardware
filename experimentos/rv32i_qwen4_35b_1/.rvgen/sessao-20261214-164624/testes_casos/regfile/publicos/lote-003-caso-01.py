import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_regfile_write_port_edge_triggered(dut):
    """
    Focal behavior: the write port is edge-triggered, not level-triggered.

    With rst deasserted and clk held at a constant level, asserting rd_write
    with a non-zero target and a non-zero pattern commits nothing: both
    asynchronous read ports keep reporting the reference-model value
    bit-for-bit for the whole presentation interval.

    Support only (not counted as new coverage):
      - BRP-0 re-establishes the all-zero baseline.
      - The rising-transition commit relation is consumed as a prerequisite
        witness and is not re-tested here.
    """
    # Software reference model.  BRP-0 forces every register to zero and no
    # commit occurs during this test, so ref remains all-zero throughout.
    ref = [0x00000000] * 32

    # Representative non-zero write target and a second non-zero register.
    TARGET = 0x09   # x9  : write target, observed on rs1 port
    SECOND = 0x0D   # x13 : second register, observed on rs2 port

    # Non-zero write pattern, distinct from the zero baseline.
    PATTERN = 0x12345678
    assert PATTERN != 0x00000000, "test setup: write pattern must be non-zero"

    # ------------------------------------------------------------------
    # BRP-0 (support): assert reset with the clock held at a constant
    # level (no toggling, no edges), then deassert reset with the clock
    # still held at that constant level.
    # ------------------------------------------------------------------
    dut.clk.value = 1
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    # Mirror the asynchronous destructive reset in the reference model.
    for i in range(1, 32):
        ref[i] = 0x00000000

    # Deassert reset with the clock still held constant (no edge generated).
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # ------------------------------------------------------------------
    # Point the read ports at the target and the second register.
    # ------------------------------------------------------------------
    dut.rs1_addr.value = TARGET
    dut.rs2_addr.value = SECOND
    await Timer(1, unit="ns")

    # Verify the zero baseline on both ports (support prerequisite).
    rs1_base = int(dut.rs1_data.value)
    rs2_base = int(dut.rs2_data.value)
    assert rs1_base == ref[TARGET], (
        "BRP-0 baseline: expected rs1_data=0x%08X, observed 0x%08X"
        % (ref[TARGET], rs1_base))
    assert rs2_base == ref[SECOND], (
        "BRP-0 baseline: expected rs2_data=0x%08X, observed 0x%08X"
        % (ref[SECOND], rs2_base))

    # ------------------------------------------------------------------
    # Focal stimulus: present one write cycle with clk held at a constant
    # level so that no rising edge is generated.
    # ------------------------------------------------------------------
    dut.rd_write.value = 1       # write enable asserted
    dut.rd_addr.value = TARGET   # non-zero write target
    dut.rd_data.value = PATTERN  # non-zero pattern distinct from baseline
    # Let the inputs settle before the first observation.
    await Timer(1, unit="ns")

    # Observation point 1: inputs settled, before any clock edge.
    rs1_obs = int(dut.rs1_data.value)
    rs2_obs = int(dut.rs2_data.value)
    assert rs1_obs == ref[TARGET], (
        "inputs settled: expected rs1_data=0x%08X, observed 0x%08X"
        % (ref[TARGET], rs1_obs))
    assert rs2_obs == ref[SECOND], (
        "inputs settled: expected rs2_data=0x%08X, observed 0x%08X"
        % (ref[SECOND], rs2_obs))

    # ------------------------------------------------------------------
    # Hold clk at a constant level for the presentation interval and
    # sample repeatedly: no bit of either read output may change, and the
    # reference model must not be updated.
    # ------------------------------------------------------------------
    for step in range(6):
        await Timer(1, unit="ns")
        rs1_now = int(dut.rs1_data.value)
        rs2_now = int(dut.rs2_data.value)
        assert rs1_now == ref[TARGET], (
            "interval step %d: expected rs1_data=0x%08X, observed 0x%08X"
            % (step, ref[TARGET], rs1_now))
        assert rs2_now == ref[SECOND], (
            "interval step %d: expected rs2_data=0x%08X, observed 0x%08X"
            % (step, ref[SECOND], rs2_now))
        assert rs1_now == rs1_obs, (
            "interval step %d: rs1_data changed from 0x%08X to 0x%08X "
            "while clk held constant" % (step, rs1_obs, rs1_now))
        assert rs2_now == rs2_obs, (
            "interval step %d: rs2_data changed from 0x%08X to 0x%08X "
            "while clk held constant" % (step, rs2_obs, rs2_now))

    # Observation point 2: after the presentation interval has settled.
    await Timer(1, unit="ns")
    rs1_final = int(dut.rs1_data.value)
    rs2_final = int(dut.rs2_data.value)
    assert rs1_final == ref[TARGET], (
        "interval settled: expected rs1_data=0x%08X, observed 0x%08X"
        % (ref[TARGET], rs1_final))
    assert rs2_final == ref[SECOND], (
        "interval settled: expected rs2_data=0x%08X, observed 0x%08X"
        % (ref[SECOND], rs2_final))

    # ------------------------------------------------------------------
    # Leave the DUT in a known state: re-assert reset (support only).
    # ------------------------------------------------------------------
    dut.rst.value = 1
    dut.rd_write.value = 0
    await Timer(1, unit="ns")
