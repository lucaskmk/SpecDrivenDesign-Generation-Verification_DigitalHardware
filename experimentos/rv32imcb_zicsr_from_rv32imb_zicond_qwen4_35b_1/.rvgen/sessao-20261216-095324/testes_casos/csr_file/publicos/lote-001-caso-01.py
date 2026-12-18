import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_cycle_counter_increments_on_first_edge_after_reset(dut):
    # Initialize: assert asynchronous reset, hold clk stable at 0, and drive
    # every update-control input inactive so no other update source can
    # contribute. csr_addr selects the cycle-counter low address (mcycle).
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0xB00  # mcycle (cycle counter low address)
    dut.sys_op.value = 0x0      # no CSR write
    dut.rs1_data.value = 0x00000000
    dut.zimm.value = 0x0
    dut.trap_en.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")

    # Release reset while the clock is idle (no edge).
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support baseline (not new coverage): with reset released and no edge
    # yet, the cycle counter still reads its reset value 0x00000000.
    baseline = int(dut.csr_rdata.value)
    assert baseline == 0x00000000, (
        f"expected cycle counter at reset value 0x00000000 after reset "
        f"release, observed 0x{baseline:08X}"
    )

    # Exactly one clock transition with reset deasserted.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Public observation: the cycle-counter low address reads exactly one
    # greater than its reset value after the transition. The read is purely
    # combinational and uses only declared ports.
    observed = int(dut.csr_rdata.value)
    assert observed == 0x00000001, (
        f"expected cycle counter 0x00000001 after one clock transition "
        f"post-reset, observed 0x{observed:08X}"
    )
