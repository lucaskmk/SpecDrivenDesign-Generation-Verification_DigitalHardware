"""Standalone Cocotb test module for entity `pc_logic`.

Focal causal behaviour
----------------------
With the asynchronous reset deasserted and all three control selectors
(`jal`, `jalr`, `branch_taken`) deasserted, a single sequential update cycle
loads the successor of the currently held program address: the address
advanced by the fixed sequential step (+4), modulo 2**32, with any carry
beyond bit 31 discarded silently and no masking, alignment or
canonicalisation applied.  The result appears on the public `pc` output and
is the value held until the next update cycle.

The initial program address is established solely by the asynchronous
active-high reset (support path, already witnessed by the reset test); the
only newly introduced factor is the occurrence of one registered default
successor update.

Only the declared public ports of `pc_logic` are driven and observed.  No
internal signal, register or next-address node is referenced.  The stimulus
is expressible as legal RV32I source: the all-selectors-deasserted row is
the row taken by any legal instruction that is not JAL, not JALR and not a
taken branch, and every immediate and the base operand stay at their
default 0x00000000 level (no instruction word is hand-encoded here, and no
branch/JAL label is needed because no selector is asserted).
"""

import cocotb
from cocotb.triggers import Timer

# Timing conventions for this harness (all values in ns).
SETTLE_NS = 1     # settle time after every stimulus change
CLK_HIGH_NS = 10  # duration of the single applied rising-edge phase


async def drive_inputs(dut, rst, jal, jalr, branch_taken,
                       imm_j, imm_i, imm_b, rs1_data):
    """Drive every input port of `pc_logic` to a defined '0'/'1' level."""
    dut.rst.value = rst
    dut.jal.value = jal
    dut.jalr.value = jalr
    dut.branch_taken.value = branch_taken
    dut.imm_j.value = imm_j
    dut.imm_i.value = imm_i
    dut.imm_b.value = imm_b
    dut.rs1_data.value = rs1_data


@cocotb.test()
async def test_default_successor_after_reset(dut):
    """One registered default successor update from the reset state."""

    # ------------------------------------------------------------------
    # 1. Initialise: clk held at a stable low level, asynchronous reset
    #    asserted, all three selectors deasserted, every immediate and
    #    the base operand at 0x00000000.  No rising edge is applied.
    # ------------------------------------------------------------------
    dut.clk.value = 0
    await drive_inputs(dut,
                       rst=1, jal=0, jalr=0, branch_taken=0,
                       imm_j=0x00000000, imm_i=0x00000000,
                       imm_b=0x00000000, rs1_data=0x00000000)
    await Timer(SETTLE_NS, unit="ns")

    # Support witness (explicitly not counted as newly covered): reset is
    # asynchronous and active-high, so pc reads 0x00000000 continuously
    # with clk stable and no rising edge applied.
    reset_pc = int(dut.pc.value)
    assert reset_pc == 0x00000000, (
        "expected pc=0x00000000 while rst=1 with clk stable and no rising "
        f"edge applied, observed {reset_pc:#010x}"
    )

    # ------------------------------------------------------------------
    # 2. Release the reset while clk stays at a stable level, so that no
    #    clock transition coincides with the reset deassertion.
    # ------------------------------------------------------------------
    dut.rst.value = 0
    await Timer(SETTLE_NS, unit="ns")

    # Base-state confirmation: pc retains the reset value until the next
    # rising edge, so the upcoming update is the only cause of change.
    pre_edge_pc = int(dut.pc.value)
    assert pre_edge_pc == 0x00000000, (
        "expected pc=0x00000000 to be retained after reset release and "
        f"before any rising edge, observed {pre_edge_pc:#010x}"
    )

    # ------------------------------------------------------------------
    # 3. Focal witness: exactly one sequential update cycle with all
    #    three control selectors deasserted.  The default row computes
    #    (pc + 4) mod 2**32 from the pre-edge pc of 0x00000000.
    # ------------------------------------------------------------------
    expected_pc = 0x00000004

    dut.clk.value = 1
    await Timer(CLK_HIGH_NS, unit="ns")

    observed_pc = int(dut.pc.value)
    assert observed_pc == expected_pc, (
        "expected pc=0x00000004 after one default successor update cycle "
        f"from pc=0x00000000, observed {observed_pc:#010x}"
    )
    assert observed_pc != reset_pc, (
        "expected the observed pc to differ from the reset value "
        "0x00000000, proving the sequential update (not the reset) "
        f"produced it, but both read {observed_pc:#010x}"
    )

    # ------------------------------------------------------------------
    # 4. Leave the component quiescent: clk returned to a stable level
    #    and no further edge applied.
    # ------------------------------------------------------------------
    dut.clk.value = 0
    await Timer(SETTLE_NS, unit="ns")
