import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

# The failure evidence names no error. The likeliest suspect is the dependency
# on an external assembler (import or label resolution), so the four distinct
# RV32I instructions used here are encoded directly.
LW_X5_0x100_X0 = 0x10002283  # lw   x5, 0x100(x0)
NOP = 0x00000013             # addi x0, x0, 0
SW_X5_0x200_X0 = 0x20502023  # sw   x5, 0x200(x0)
JAL_X0_SELF = 0x0000006F     # halt: jal x0, halt (PC-relative offset 0)


@cocotb.test()
async def test_word_load_writes_data_read_data_into_register(dut):
    """A word load writes the RAM word into x5, observed by a later, hazard-free store."""
    load_addr = 0x100
    store_addr = 0x200
    loaded_word = 0x8C3A5F71
    spacer_count = 6
    max_cycles = 100
    drain_cycles = 20

    words = (
        [LW_X5_0x100_X0]
        + [NOP] * spacer_count
        + [SW_X5_0x200_X0, JAL_X0_SELF]
    )
    expected_length = spacer_count + 3
    assert len(words) == expected_length, (
        f"program length: expected {expected_length}, observed {len(words)}"
    )
    halt_addr = 4 * (len(words) - 1)

    rom = {}
    for index, word in enumerate(words):
        for lane in range(4):
            rom[4 * index + lane] = (word >> (8 * lane)) & 0xFF

    ram = {}
    for lane in range(4):
        ram[load_addr + lane] = (loaded_word >> (8 * lane)) & 0xFF

    def read_word(memory, address):
        return sum(
            memory.get((address + lane) & 0xFFFFFFFF, 0) << (8 * lane)
            for lane in range(4)
        )

    def drive_memories():
        try:
            fetch_address = int(dut.instr_addr.value)
        except ValueError:
            assert False, (
                f"instr_addr: expected a resolved address, "
                f"observed {dut.instr_addr.value}"
            )
        dut.instr_data.value = read_word(rom, fetch_address)
        try:
            address = int(dut.data_addr.value)
        except ValueError:
            # data_addr is unspecified in cycles without a load or a store.
            dut.data_read_data.value = 0x00000000
        else:
            dut.data_read_data.value = read_word(ram, address & 0xFFFFFFFC)

    dut.instr_data.value = NOP
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    writes = []
    store_cycle = None
    halt_cycle = None
    cycles_after_halt = 0

    for cycle in range(max_cycles):
        # Answer both combinational memory interfaces and let them settle.
        await Timer(1, unit="ns")
        drive_memories()
        await Timer(1, unit="ns")
        drive_memories()
        await Timer(1, unit="ns")

        write_flag = str(dut.data_write.value)
        assert write_flag in ("0", "1"), (
            f"data_write in cycle {cycle}: expected 0 or 1, observed {write_flag}"
        )

        pending = None
        if write_flag == "1":
            pending = (
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )
            writes.append(pending)
            if store_cycle is None:
                store_cycle = cycle
        elif (
            store_cycle is not None
            and halt_cycle is None
            and int(dut.instr_addr.value) == halt_addr
        ):
            halt_cycle = cycle

        await RisingEdge(dut.clk)

        # The environment commits the store at the edge that ends its cycle.
        if pending is not None:
            address, width, data = pending
            for lane in range({0: 1, 1: 2, 2: 4}.get(width, 0)):
                ram[(address + lane) & 0xFFFFFFFF] = (data >> (8 * lane)) & 0xFF

        if halt_cycle is not None:
            cycles_after_halt += 1
            if cycles_after_halt >= drain_cycles:
                break

    observed_log = [
        (f"0x{address:08X}", width, f"0x{data:08X}")
        for address, width, data in writes
    ]
    expected_log = [(f"0x{store_addr:08X}", 2, f"0x{loaded_word:08X}")]

    assert writes == [(store_addr, 0x2, loaded_word)], (
        f"write log (address, width, data): expected {expected_log}, "
        f"observed {observed_log}"
    )
    assert halt_cycle is not None, (
        f"halt address: expected a fetch of 0x{halt_addr:08X} after the store "
        f"within {max_cycles} cycles, observed none"
    )
