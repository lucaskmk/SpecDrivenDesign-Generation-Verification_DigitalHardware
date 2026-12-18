import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sequential_pc_advancement(dut):
    """Sequential PC advancement: after a legal non-control instruction completes,
    instr_addr reports the sequential successor address (PC + 4).

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : instr_addr
    """
    # Legal non-control instruction at PC 0. The halt loop at PC 4 keeps the
    # program well-formed; it is not executed by this test.
    program = assemble_rv32i(
        "addi x1, x0, 5\n"
        "halt: jal x0, halt\n"
    )

    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())
    await Timer(1, unit="ns")

    # Support witness (not new coverage): while rst is asserted, the public
    # instruction address must read 0x00000000. This establishes the starting PC.
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 while rst=1, observed 0x{observed:08x}"
    )

    # Present the legal non-control instruction at the current PC (0x00000000)
    # while reset is still asserted, so it is ready for the first post-reset edge.
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")

    # Deassert reset. Per the contract, deasserting reset does not change the PC;
    # execution resumes at address zero on the next rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # One rising edge completes the instruction at PC 0. Since the instruction is
    # a non-control instruction, the next PC is PC + 4.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # New coverage: the sequential successor address is observable on instr_addr.
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected instr_addr 0x00000004 after the instruction at PC 0 completes, "
        f"observed 0x{observed:08x}"
    )
