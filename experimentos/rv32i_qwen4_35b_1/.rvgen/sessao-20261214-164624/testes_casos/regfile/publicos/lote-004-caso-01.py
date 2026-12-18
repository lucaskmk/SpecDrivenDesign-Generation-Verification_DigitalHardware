import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_destructive_reset_clears_storage(dut):
    """
    Focal behavior: Asynchronous reset clears register storage.

    A word committed before reset must not be observable after reset is
    deasserted with the clock idle. This distinguishes a destructive reset
    (storage clear) from an output-mask-only implementation that would
    expose stale contents the instant rst falls.

    Ports used (all verified against entity regfile):
      inputs  : clk, rst, rs1_addr, rs2_addr, rd_addr, rd_data, rd_write
      outputs : rs1_data, rs2_data
    """

    # Value sets from the normative contract:
    #   V(n) = 0x01010101 * n  (byte pattern n replicated four times)
    #   W(n) = not V(n)
    # For n=1: V(1)=0x01010101, W(1)=0xFEFEFEFE.
    V1 = 0x01010101
    W1 = 0xFEFEFEFE

    # Drive every input to a known value before the first read.
    # clk held low: no rising edge is generated.
    dut.clk.value = 0
    dut.rst.value = 1          # asynchronous reset asserted (active-high)
    dut.rs1_addr.value = 0x01  # x1: the register that will be populated
    dut.rs2_addr.value = 0x00  # x0: hardwired zero register
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0     # no write intent during reset

    # BRP-0: establish zero baseline.
    # Reset is asynchronous and level-sensitive: wait for it to take effect
    # without any clock edge.
    await Timer(1, unit="ns")

    # Deassert reset with clk still idle (no clock transition).
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # --- Support: populate x1 with a distinguishable non-zero word ---
    # Use the already-witnessed single-commit relation: one rising edge with
    # rst='0', rd_write='1', rd_addr=0x01, rd_data=V1.
    # Set up write inputs and let them settle before the clock edge.
    dut.rd_addr.value = 0x01
    dut.rd_data.value = V1
    dut.rd_write.value = 1
    await Timer(1, unit="ns")

    # Apply the rising edge (clk 0 -> 1). rst is stable at '0'.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Observation point 1: after the pre-reset commit has settled.
    # rs1_data (x1) must show the committed word; rs2_data (x0) is zero.
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == V1, (
        "expected rs1_data=0x%08X after pre-reset commit, observed 0x%08X"
        % (V1, rs1_val))
    assert rs2_val == 0x00000000, (
        "expected rs2_data=0x00000000 (x0 hardwired), observed 0x%08X"
        % rs2_val)

    # Disable write and return clk to idle low (falling edge; no commit).
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # --- Focal: assert reset with clock idle (no clock transition) ---
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Observation point 2: reset asserted, clock idle.
    # Both ports must report the zero baseline immediately.
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == 0x00000000, (
        "expected rs1_data=0x00000000 during reset, observed 0x%08X"
        % rs1_val)
    assert rs2_val == 0x00000000, (
        "expected rs2_data=0x00000000 during reset, observed 0x%08X"
        % rs2_val)

    # --- Focal: deassert reset with clock still idle (no transition) ---
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Observation point 3 (FOCAL): after reset deasserted, clock idle.
    # rs1_data (x1) must read 0x00000000, NOT the previously committed V1.
    # An output-mask-only implementation would expose V1 here.
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == 0x00000000, (
        "expected rs1_data=0x00000000 after reset deassert (storage cleared), "
        "observed 0x%08X (pre-reset value must not reappear)" % rs1_val)
    assert rs2_val == 0x00000000, (
        "expected rs2_data=0x00000000 after reset deassert, observed 0x%08X"
        % rs2_val)

    # --- Support (liveness negative control): re-commit to prove read path live ---
    # Commit W1 to x1 and read it back. This proves the post-reset zero is
    # cleared storage, not a permanently masked output.
    dut.rd_addr.value = 0x01
    dut.rd_data.value = W1
    dut.rd_write.value = 1
    await Timer(1, unit="ns")

    # Apply rising edge (clk 0 -> 1). rst is stable at '0'.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Observation point 4: liveness re-commit readable.
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == W1, (
        "expected rs1_data=0x%08X after liveness re-commit, observed 0x%08X"
        % (W1, rs1_val))
    assert rs2_val == 0x00000000, (
        "expected rs2_data=0x00000000 (x0 hardwired), observed 0x%08X"
        % rs2_val)

    # Leave DUT in a known state: reset asserted, clock idle.
    dut.rd_write.value = 0
    dut.clk.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 1
    await Timer(1, unit="ns")
