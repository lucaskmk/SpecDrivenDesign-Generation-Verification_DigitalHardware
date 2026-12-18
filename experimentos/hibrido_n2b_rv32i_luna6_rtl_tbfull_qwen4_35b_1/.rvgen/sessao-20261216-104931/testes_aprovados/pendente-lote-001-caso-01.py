import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sequential_pc_advance(dut):
    """With rst deasserted, a non-control instruction advances the PC by four bytes.

    The CPU exposes the current PC on instr_addr, fetches the instruction word
    at that address, and on a rising clock edge updates the PC to PC+4 for an
    instruction that is neither a taken branch nor a jump. data_write remains
    zero for this non-store instruction.
    """
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.data_read_data.value = 0x00000000

    # Build a short program: one non-control immediate arithmetic instruction
    # followed by a self-contained halt loop.
    program = assemble_rv32i(
        "addi x1, x0, 1\n"
        "halt: jal x0, halt\n"
    )

    # The instruction word present at the reset address while reset is asserted.
    dut.instr_data.value = program[0x00000000]

    # Reset is asynchronous: allow simulation time without any rising edge.
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        "expected instr_addr 0x00000000 while rst is asserted, "
        "observed " + hex(int(dut.instr_addr.value))
    )

    # Deassert reset without an intervening clock edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # No rising edge has occurred yet, so the PC must still be the reset value.
    assert int(dut.instr_addr.value) == 0x00000000, (
        "expected instr_addr 0x00000000 immediately after deasserting rst, "
        "observed " + hex(int(dut.instr_addr.value))
    )

    # Prepare the instruction for the current PC before the first execution edge.
    addr = int(dut.instr_addr.value)
    dut.instr_data.value = program[addr]

    # data_write must be zero for this non-store instruction before any edge.
    # data_write is a combinational decode of the fetched instruction, so it is
    # already valid with clk held low and no clock running yet.
    assert int(dut.data_write.value) == 0, (
        "expected data_write 0 for a non-store instruction before the edge, "
        "observed " + str(int(dut.data_write.value))
    )

    # Start a single clock for normal execution. The clock begins low, and the
    # first rising edge is awaited immediately below with no intervening delay,
    # so exactly one execution edge is applied and no earlier edge can slip by.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Apply the first (and only) rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # The PC must have advanced to PC+4.
    assert int(dut.instr_addr.value) == 0x00000004, (
        "expected instr_addr 0x00000004 after the first non-control instruction, "
        "observed " + hex(int(dut.instr_addr.value))
    )

    # data_write must remain zero for the next non-store instruction (halt loop).
    assert int(dut.data_write.value) == 0, (
        "expected data_write 0 for the following non-store instruction, "
        "observed " + str(int(dut.data_write.value))
    )
