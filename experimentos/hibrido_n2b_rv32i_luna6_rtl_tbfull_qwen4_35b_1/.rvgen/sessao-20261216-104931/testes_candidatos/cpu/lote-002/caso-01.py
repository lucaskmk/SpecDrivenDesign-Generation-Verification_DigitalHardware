import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_taken_branch_overrides_sequential(dut):
    """Taken conditional branch: next PC is PC + B, not PC + 4."""
    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Program: the first instruction is a BEQ with both sources reading zero
    # (x0 == x0), so the branch is taken. Two filler instructions make the
    # branch offset 12 bytes, ensuring PC + B differs from PC + 4. The target
    # is a self-contained halt loop.
    program = assemble_rv32i(
        "beq x0, x0, target\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "target: jal x0, target\n"
    )

    # Drive every input port to a known value before any observation.
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset: allow simulation time without a rising edge.
    await Timer(1, unit="ns")

    # Deassert reset without a clock edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # After reset the PC must be zero, exposing the branch instruction address.
    pc_before = int(dut.instr_addr.value)
    assert pc_before == 0x00000000, (
        "expected instr_addr 0x00000000 after reset, observed " +
        hex(pc_before)
    )

    # Fetch the instruction word at the current PC (the BEQ at address 0).
    dut.instr_data.value = program[pc_before]

    # Let combinational outputs settle before the rising edge.
    await Timer(1, unit="ns")

    # A branch is not a store: data_write must be zero.
    assert int(dut.data_write.value) == 0, (
        "expected data_write 0 for a taken branch, observed " +
        str(int(dut.data_write.value))
    )

    # Apply the rising edge that commits the branch.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After the edge, the PC must be the branch target (PC + B = 0 + 12),
    # not the sequential next instruction (PC + 4 = 4).
    pc_after = int(dut.instr_addr.value)
    assert pc_after == 0x0000000C, (
        "expected instr_addr 0x0000000C (branch target) after taken BEQ, "
        "observed " + hex(pc_after)
    )
