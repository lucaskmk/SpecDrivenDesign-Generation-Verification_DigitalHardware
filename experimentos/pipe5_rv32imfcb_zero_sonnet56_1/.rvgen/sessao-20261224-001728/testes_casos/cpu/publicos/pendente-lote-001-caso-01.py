import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_first_store_after_reset_writes_once_between_e3_and_e4(dut):
    """A store of x0 at the reset address writes exactly once, between E3 and E4."""
    store_address = 0x00000100
    word_width_code = 0x2
    expected_cycle = 3  # cycle N lies between rising edges E_N and E_(N+1)
    observed_cycles = 40

    # Hand-encoded so the testbench has no dependency on an external assembler.
    words = [
        0x10002023,  # sw x0, 0x100(x0)
        0x0000006F,  # halt: jal x0, halt
    ]
    rom = b"".join((word & 0xFFFFFFFF).to_bytes(4, "little") for word in words)

    def drive_instruction():
        """Answer the current fetch address; unprogrammed bytes read as zero."""
        address = int(dut.instr_addr.value)
        chunk = rom[address:address + 4].ljust(4, b"\x00")
        dut.instr_data.value = int.from_bytes(chunk, "little")

    # Hold reset across several edges with all inputs known.
    dut.rst.value = 1
    dut.clk.value = 0
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    drive_instruction()
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for sample in range(3):
        await FallingEdge(dut.clk)
        drive_instruction()
        await Timer(1, unit="ns")
        observed = int(dut.data_write.value)
        assert observed == 0, (
            f"data_write during reset (sample {sample}): expected 0, observed {observed}"
        )

    # Release away from the rising edge: the next rising edge is E1.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    drive_instruction()

    writes = []

    def observe(cycle):
        """Record the data port only in cycles that carry a write."""
        write = int(dut.data_write.value)
        if write == 1:
            writes.append(
                (
                    cycle,
                    int(dut.data_addr.value),
                    int(dut.data_width.value),
                    int(dut.data_write_data.value),
                )
            )

    # Cycle 0: after release and before E1.
    await Timer(1, unit="ns")
    observe(0)

    for cycle in range(1, observed_cycles + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        drive_instruction()
        await FallingEdge(dut.clk)
        observe(cycle)

    expected = [(expected_cycle, store_address, word_width_code, 0x00000000)]
    assert writes == expected, (
        "writes as (cycle, data_addr, data_width, data_write_data): "
        f"expected {expected}, observed {writes}"
    )
