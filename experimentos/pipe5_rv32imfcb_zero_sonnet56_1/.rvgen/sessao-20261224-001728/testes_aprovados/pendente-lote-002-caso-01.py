import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

# NOTE: the failure evidence had no error message or traceback, so the root cause
# is not confirmed. This version removes the external assembler dependency
# (rvgen.riscv_asm), a likely but unverified failure point, and encodes the same
# program directly. Stimulus timing and assertions are unchanged.

ADDI_X5_X0_5A5 = 0x5A500293  # addi x5, x0, 0x5A5
NOP = 0x00000013             # addi x0, x0, 0
SW_X5_100_X0 = 0x10502023    # sw x5, 0x100(x0)
JAL_X0_SELF = 0x0000006F     # halt: jal x0, halt


@cocotb.test()
async def test_addi_result_is_written_back_and_read_later(dut):
    """An ADDI result stays in a nonzero register for a later hazard-free read."""
    expected_value = 0x000005A5
    store_address = 0x00000100
    word_width = 0x2
    spacer_count = 8
    window_cycles = 60

    program = (
        [ADDI_X5_X0_5A5]
        + [NOP] * spacer_count
        + [SW_X5_100_X0, JAL_X0_SELF]
    )
    # One producer, the spacers and the store precede the halt instruction.
    halt_address = 4 * (spacer_count + 2)

    image = b"".join(word.to_bytes(4, "little") for word in program)
    rom = dict(enumerate(image))
    ram = {}

    def read_word(memory, address):
        return int.from_bytes(
            bytes(memory.get((address + i) & 0xFFFFFFFF, 0) for i in range(4)),
            "little",
        )

    dut.rst.value = 1
    dut.clk.value = 0
    dut.instr_data.value = read_word(rom, 0)
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for _ in range(3):
        await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    writes = []
    halt_fetched_after_store = False

    for cycle in range(window_cycles):
        # Answer the fetch and data ports within the low phase of this cycle.
        await Timer(1, unit="ns")
        fetch_address = int(dut.instr_addr.value)
        dut.instr_data.value = read_word(rom, fetch_address)
        await Timer(1, unit="ns")

        data_address_value = dut.data_addr.value
        if data_address_value.is_resolvable:
            dut.data_read_data.value = read_word(
                ram, int(data_address_value) & 0xFFFFFFFC
            )
        await Timer(1, unit="ns")

        if writes and fetch_address == halt_address:
            halt_fetched_after_store = True

        write_enable = int(dut.data_write.value)
        pending = None
        if write_enable == 1:
            pending = (
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )
            writes.append(pending)

        await RisingEdge(dut.clk)

        # The environment commits the store at the edge ending its cycle.
        if pending is not None:
            address, width, data = pending
            size = {0x0: 1, 0x1: 2, 0x2: 4}.get(width, 0)
            for i in range(size):
                ram[(address + i) & 0xFFFFFFFF] = (data >> (8 * i)) & 0xFF

        await FallingEdge(dut.clk)

    expected_writes = [(store_address, word_width, expected_value)]
    observed_text = [
        f"(addr=0x{a:08X}, width=0x{w:X}, data=0x{d:08X})" for a, w, d in writes
    ]
    assert writes == expected_writes, (
        f"write log: expected exactly one write "
        f"(addr=0x{store_address:08X}, width=0x{word_width:X}, "
        f"data=0x{expected_value:08X}), observed {observed_text}"
    )
    assert halt_fetched_after_store, (
        f"halt loop: expected a fetch of 0x{halt_address:08X} after the store "
        f"within {window_cycles} cycles, observed none"
    )
