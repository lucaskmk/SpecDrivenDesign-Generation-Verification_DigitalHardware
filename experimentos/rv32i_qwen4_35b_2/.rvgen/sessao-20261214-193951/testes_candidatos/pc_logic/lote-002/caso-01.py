import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_jal_priority_row_loads_pc_plus_imm_j(dut):
    """JAL priority row: from the reset-established pc=0x00000000, a single
    registered update with jal asserted loads (pc + imm_j) mod 2^32 onto pc."""

    # Drive every input port to a defined, known level before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_j.value = 0x00000000
    dut.imm_i.value = 0x00000000
    dut.imm_b.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.branch_taken.value = 0
    dut.jal.value = 0
    dut.jalr.value = 0

    # Prerequisite support (reused verbatim, not new coverage): the
    # asynchronous active-high reset holds pc at 0x00000000 with no rising
    # edge applied.
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 from asynchronous reset, "
        f"observed {int(dut.pc.value):#010x}"
    )

    # De-assert reset while clk is held low so no edge coincides with release.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # New factor: activate the JAL priority row (jal=1) while jalr and
    # branch_taken stay de-asserted, and drive a nonzero imm_j distinguishable
    # from the fixed sequential step (+4).
    dut.jal.value = 1
    dut.jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm_j.value = 0x00000020
    await Timer(1, unit="ns")  # stimulus stable before the rising edge

    # Permit exactly one registered successor update cycle.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.pc.value)

    # Observed pc equals (0x00000000 + imm_j) mod 2^32, i.e. imm_j itself,
    # on the full 32-bit public pc output.
    assert observed == 0x00000020, (
        f"expected pc=0x00000020 from the jal row, "
        f"observed {observed:#010x}"
    )

    # Observed pc differs from the default-row successor 0x00000004, proving
    # the jal row (not the previously witnessed default row) produced it.
    assert observed != 0x00000004, (
        f"jal row must not produce the default successor 0x00000004, "
        f"observed {observed:#010x}"
    )
