import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_store_transaction_presentation(dut):
    """Focal behavior: store transaction presentation on the public data bus.

    During a word store (SW) the CPU must drive data_write to its active level
    for the instruction cycle, encode the word access size on data_width,
    expose the unmasked byte effective address formed from the base register
    and the store offset, and place the unshifted source register value on
    data_write_data. The external RAM model captures that value at that byte
    address on the committing rising edge. The immediately preceding and
    following non-store instructions keep data_write inactive, confirming the
    assertion is caused by the store and not by a constantly driven bus.
    """

    # Program: a support ADDI initializes a nonzero source register, a focal
    # SW stores it through the zero register (so the byte effective address is
    # exactly the store offset 0x40, distinct from the surrounding RAM bytes),
    # and a self-targeting JAL ends execution in a bounded halt loop.
    program = assemble_rv32i(
        "addi x5, x0, 0x123\n"
        "sw x5, 0x40(x0)\n"
        "halt: jal x0, halt\n"
    )

    # External RAM model: word-addressed with distinct surrounding patterns so
    # an incorrect source register, width, or address cannot accidentally pass.
    ram = {addr: (0xA5A50000 | addr) for addr in range(0x000, 0x100, 4)}

    # One single shared clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, "ns").start())

    # Drive every input port to a known value and assert asynchronous reset.
    dut.rst.value = 1
    dut.instr_data.value = program[0x0]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    # Deassert reset without a clock edge; execution resumes at PC 0x0.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # --- Support instruction cycle (PC 0x0): ADDI x5, x0, 0x123 ---
    # Setup only: it establishes the nonzero source value. Its writeback is
    # not asserted as new coverage; only data_write polarity is observed.
    dut.instr_data.value = program[0x0]
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        "expected data_write inactive during the non-store support instruction, "
        "observed " + str(int(dut.data_write.value))
    )

    # Commit the support instruction; PC advances to 0x4.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # --- Focal instruction cycle (PC 0x4): SW x5, 0x40(x0) ---
    dut.instr_data.value = program[0x4]
    await Timer(1, unit="ns")

    # Sample the store transaction on the public bus before the edge.
    obs_write = int(dut.data_write.value)
    obs_width = int(dut.data_width.value)
    obs_addr = int(dut.data_addr.value)
    obs_wdata = int(dut.data_write_data.value)

    assert obs_write == 1, (
        "expected data_write active during the store cycle, observed "
        + str(obs_write)
    )
    assert obs_width == 0x2, (
        "expected data_width 0x2 (word access) for SW, observed "
        + hex(obs_width)
    )
    assert obs_addr == 0x40, (
        "expected unmasked byte effective address 0x00000040 (x0 + 0x40), "
        "observed " + hex(obs_addr)
    )
    assert obs_wdata == 0x123, (
        "expected unshifted source register value 0x00000123 on "
        "data_write_data, observed " + hex(obs_wdata)
    )

    # The committing rising edge: the external RAM model captures the store.
    await RisingEdge(dut.clk)
    if obs_write == 1 and obs_width == 0x2:
        ram[obs_addr & 0xFFFFFFFC] = obs_wdata & 0xFFFFFFFF
    await Timer(1, unit="ns")

    # Confirm the captured effect and that surrounding bytes are unchanged.
    assert ram[0x40] == 0x123, (
        "expected RAM word at 0x00000040 to hold 0x00000123 after the store, "
        "observed " + hex(ram[0x40])
    )
    assert ram[0x3C] == (0xA5A50000 | 0x3C), (
        "expected surrounding RAM word at 0x0000003C unchanged, observed "
        + hex(ram[0x3C])
    )
    assert ram[0x44] == (0xA5A50000 | 0x44), (
        "expected surrounding RAM word at 0x00000044 unchanged, observed "
        + hex(ram[0x44])
    )

    # --- Following non-store instruction cycle (PC 0x8): halt loop ---
    dut.instr_data.value = program[0x8]
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        "expected data_write inactive during the non-store halt instruction, "
        "observed " + str(int(dut.data_write.value))
    )
