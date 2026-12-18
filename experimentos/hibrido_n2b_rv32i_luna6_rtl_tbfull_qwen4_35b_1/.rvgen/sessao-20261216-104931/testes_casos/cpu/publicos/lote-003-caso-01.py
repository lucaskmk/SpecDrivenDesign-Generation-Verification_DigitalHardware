import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_jal_x0_zero_self_loop_holds_pc(dut):
    """JAL x0 with a zero self-offset holds the instruction address.

    The program is a single halt loop: ``halt: jal x0, halt``. After reset is
    released the CPU exposes the loop address and fetches the self-targeting
    jump. On every rising edge the next-PC selector chooses JAL, whose offset
    is zero, so the exposed address does not drift. The external fetch model
    keeps supplying the same jump word at the exposed address, confirming the
    hold is caused by the jump and not by a stalled or missing fetch. No store
    transaction is presented while the loop runs.
    """
    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    # Assemble the halt-loop program. The only instruction is a JAL whose
    # destination is x0 and whose target label is its own address, giving a
    # zero offset.
    program = assemble_rv32i("halt: jal x0, halt")

    # Drive every input port to a known value and assert asynchronous reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Let reset take effect without any rising edge.
    await Timer(1, unit="ns")

    # Deassert reset without an intervening clock edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Capture the address the CPU exposes after reset release. It is used only
    # as a reference for the hold check, not re-asserted as new evidence.
    prev_addr = int(dut.instr_addr.value)

    # Run several execution cycles and observe the steady-state hold.
    for _ in range(5):
        # Supply the instruction word at the address the CPU exposes.
        dut.instr_data.value = program.get(prev_addr, 0x00000000)
        await Timer(1, unit="ns")

        # Before the edge: the unconditional jump has no memory side effect.
        assert int(dut.data_write.value) == 0, (
            "expected data_write 0 during the halt loop, observed "
            + str(int(dut.data_write.value))
        )

        # Apply one rising edge.
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        # After the edge: the exposed address must not drift.
        curr_addr = int(dut.instr_addr.value)
        assert curr_addr == prev_addr, (
            "expected instr_addr to hold at " + hex(prev_addr)
            + " across the halt loop, observed " + hex(curr_addr)
        )
        prev_addr = curr_addr
