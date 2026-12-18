import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge
from rvgen.riscv_asm import assemble_rv32i


def assert_defined(val, name):
    """Assert that a signal value carries no undefined logic level (U, X, Z)."""
    s = str(val)
    for c in s:
        assert c not in ('U', 'X', 'Z', 'u', 'x', 'z'), (
            f"{name} contains undefined logic level: {s}"
        )


@cocotb.test()
async def test_taken_branch_replaces_sequential_successor(dut):
    """A taken conditional branch replaces the sequential successor with the
    branch target, observed as a fetch address that differs from the branch
    instruction's own address plus one instruction stride.

    Program layout (all addresses are word-aligned):
      0x00  addi x0, x0, 0           non-transfer, advances PC  (support)
      0x04  beq  x0, x0, target      taken branch, x0==x0       (focal)
      0x08  addi x0, x0, 0           sequential successor        (skipped)
      0x0C  target: jal x0, target   zero-offset self-jump halt  (support)

    The branch target (0x0C) is distinct from the branch's sequential
    successor (0x08), so the taken-branch successor selection and the
    equality interpretation of the branch condition are both observable
    on the public fetch port.
    """

    # Assemble the program from legal RV32I source with a label for the
    # branch target.  No hand-encoded words, no pseudoinstructions.
    program = assemble_rv32i("""
addi x0, x0, 0
beq x0, x0, target
addi x0, x0, 0
target: jal x0, target
""")

    # ------------------------------------------------------------------
    # Initialize every input port to a known value.
    # ------------------------------------------------------------------
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # ------------------------------------------------------------------
    # Support: asynchronous reset with a quiescent clock (no rising edge).
    # ------------------------------------------------------------------
    await Timer(1, unit="ns")

    # Verify reset state (support — already witnessed by the suite).
    assert_defined(dut.instr_addr.value, "instr_addr")
    assert_defined(dut.data_addr.value, "data_addr")
    assert_defined(dut.data_write.value, "data_write")
    assert_defined(dut.data_width.value, "data_width")
    assert_defined(dut.data_write_data.value, "data_write_data")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr = 0x00000000 under reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write = 0 under reset, "
        f"observed {int(dut.data_write.value)}"
    )

    # ------------------------------------------------------------------
    # Support: start the single clock while reset is still asserted.
    #
    # Any rising edge produced by the generator before the testbench has
    # aligned its edge count cannot retire an instruction, because reset
    # holds the PC at 0x00000000.  This removes the off-by-one edge that
    # occurred when the clock was started after reset release.
    # ------------------------------------------------------------------
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Align with the generator: consume the first rising edge while rst is
    # still high, then move safely past it so the next edge is unambiguous.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Reset still holds the PC at zero after the aligned edge.
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr = 0x00000000 while rst is asserted, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # ------------------------------------------------------------------
    # Support: release reset asynchronously (no clock edge required) and
    # drive the non-transfer instruction at PC=0x00.  The next rising edge
    # is now the first one that can retire an instruction.
    # ------------------------------------------------------------------
    dut.rst.value = 0
    dut.instr_data.value = program[0x00] & 0xFFFFFFFF
    await Timer(1, unit="ns")

    # The first retiring edge advances PC from 0x00 to 0x04 (sequential fetch).
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Support: confirm the sequential successor was fetched.
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected instr_addr = 0x00000004 after first edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # ------------------------------------------------------------------
    # Focal behavior: present the taken branch at PC=0x04 and commit it.
    # ------------------------------------------------------------------
    # Drive the branch instruction (beq x0, x0, target) for PC=0x04.
    dut.instr_data.value = program[0x04] & 0xFFFFFFFF
    await Timer(1, unit="ns")

    # Observation: throughout the branch cycle the data-write strobe must
    # remain deasserted and the data-width encoding must remain the
    # idle/byte value (0x0), never the reserved encoding (0x3).
    assert_defined(dut.instr_addr.value, "instr_addr")
    assert_defined(dut.data_addr.value, "data_addr")
    assert_defined(dut.data_write.value, "data_write")
    assert_defined(dut.data_width.value, "data_width")
    assert_defined(dut.data_write_data.value, "data_write_data")

    assert int(dut.data_write.value) == 0, (
        f"expected data_write = 0 during branch cycle, "
        f"observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_width.value) == 0x0, (
        f"expected data_width = 0x0 (idle/byte) during branch cycle, "
        f"observed 0x{int(dut.data_width.value):X}"
    )

    # Commit the taken branch: the rising edge loads the branch target
    # into the PC, replacing the sequential successor.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # ------------------------------------------------------------------
    # New coverage: the fetch address equals the branch target and differs
    # from the branch instruction's address plus one instruction stride.
    # ------------------------------------------------------------------
    observed_addr = int(dut.instr_addr.value)
    branch_addr = 0x00000004
    sequential_successor = branch_addr + 4   # 0x08
    expected_target = 0x0000000C             # address of the 'target' label

    assert observed_addr == expected_target, (
        f"expected instr_addr = 0x{expected_target:08X} (branch target) "
        f"after taken branch, observed 0x{observed_addr:08X}"
    )
    assert observed_addr != sequential_successor, (
        f"branch target 0x{observed_addr:08X} must differ from "
        f"sequential successor 0x{sequential_successor:08X}"
    )

    # Final undefined-level check on all public outputs after the branch.
    assert_defined(dut.instr_addr.value, "instr_addr")
    assert_defined(dut.data_addr.value, "data_addr")
    assert_defined(dut.data_write.value, "data_write")
    assert_defined(dut.data_width.value, "data_width")
    assert_defined(dut.data_write_data.value, "data_write_data")
