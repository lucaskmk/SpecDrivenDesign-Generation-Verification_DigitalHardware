import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_cycle_mirror_routing(dut):
    # Drive every input to a known no-effect setting. clk is held stable
    # (no edge) during reset and throughout the focal observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x300  # mstatus
    dut.sys_op.value = 0x0      # no CSR write requested
    dut.rs1_data.value = 0x00000000
    dut.zimm.value = 0x0
    dut.trap_en.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret.value = 0
    dut.instret_inc.value = 0

    # Support: asynchronous reset witness. rst is level-sensitive and
    # csr_rdata is combinational, so the reset value is observable with
    # no clock transition.
    await Timer(1, unit="ns")
    mstatus_reset = int(dut.csr_rdata.value)
    assert mstatus_reset == 0x00001800, (
        f"expected mstatus reset value 0x00001800, "
        f"observed 0x{mstatus_reset:08X}"
    )

    # Support: csr_addr only selects the combinational read and never
    # changes state. misa is a constant and reads identically.
    dut.csr_addr.value = 0x301  # misa
    await Timer(1, unit="ns")
    misa_val = int(dut.csr_rdata.value)
    assert misa_val == 0x40001104, (
        f"expected misa constant 0x40001104, observed 0x{misa_val:08X}"
    )

    # Support: release reset while the clock is idle (no edge). The state
    # remains at its reset values.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: commit exactly one cycle-counter increment with a single
    # rising edge. Every update-control input stays at its no-effect
    # setting, so only the unconditional mcycle increment occurs. This
    # leaves a nonzero source value for the mirror.
    dut.csr_addr.value = 0xB00  # mcycle low half
    dut.clk.value = 1           # rising edge 0 -> 1
    await Timer(1, unit="ns")   # allow the sequential update to commit
    mcycle_src = int(dut.csr_rdata.value)
    assert mcycle_src != 0, (
        f"expected nonzero cycle counter low half after one increment, "
        f"observed 0x{mcycle_src:08X}"
    )

    # Focal: with no state change and no update-control input active,
    # select the read-only cycle address and take the combinational read.
    dut.csr_addr.value = 0xC00  # cycle (read-only mirror of mcycle)
    await Timer(1, unit="ns")
    cycle_val = int(dut.csr_rdata.value)

    # Focal: re-select the cycle counter low address within the same
    # settling interval (no intervening state change) and take the second
    # read. Only the address selection varies.
    dut.csr_addr.value = 0xB00  # mcycle low half (mirror source)
    await Timer(1, unit="ns")
    mcycle_val = int(dut.csr_rdata.value)

    # Focal assertion 1: the read-only cycle address presents the current
    # contents of the cycle counter low half, bit-for-bit.
    assert cycle_val == mcycle_val, (
        f"cycle mirror mismatch: expected 0x{mcycle_val:08X} (mcycle), "
        f"observed 0x{cycle_val:08X} (cycle)"
    )

    # Focal assertion 2: the mirrored value is nonzero, distinguishing
    # genuine mirror routing from an unmapped or stuck-at-zero read.
    assert cycle_val != 0, (
        f"expected nonzero mirrored cycle value, observed 0x{cycle_val:08X}"
    )
