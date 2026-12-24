import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_forward_jal_discards_skipped_stores(dut):
    """A forward jal with rd = x0 redirects fetch and squashes the skipped stores."""
    # Hand-encoded RV32I words, so the testbench needs no external assembler.
    words = [
        0x0140006F,  # 0x00:         jal x0, target
        0x20002023,  # 0x04:         sw x0, 0x200(x0)
        0x20002223,  # 0x08:         sw x0, 0x204(x0)
        0x20002423,  # 0x0C:         sw x0, 0x208(x0)
        0x20002623,  # 0x10:         sw x0, 0x20C(x0)
        0x10002023,  # 0x14: target: sw x0, 0x100(x0)
        0x0000006F,  # 0x18: halt:   jal x0, halt
    ]
    marker_addresses = {0x200, 0x204, 0x208, 0x20C}
    target_address = 0x100
    halt_pc = 0x18
    max_cycles = 100
    drain_cycles = 30

    assert len(words) == 7, f"program size: expected 7 words, observed {len(words)}"

    rom = {}
    for index, word in enumerate(words):
        for offset in range(4):
            rom[4 * index + offset] = (word >> (8 * offset)) & 0xFF

    def fetch(address):
        return sum(
            rom.get((address + offset) & 0xFFFFFFFF, 0) << (8 * offset)
            for offset in range(4)
        ) & 0xFFFFFFFF

    dut.rst.value = 1
    dut.instr_data.value = fetch(0)
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for _ in range(2):
        await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    writes = []
    halt_cycle = None

    for cycle in range(max_cycles):
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = fetch(pc)

        await Timer(1, unit="ns")
        # Values sampled here are committed by the next rising edge.
        if int(dut.data_write.value) == 1:
            writes.append(
                (
                    int(dut.data_addr.value),
                    int(dut.data_width.value),
                    int(dut.data_write_data.value),
                )
            )

        if halt_cycle is None:
            target_written = any(write[0] == target_address for write in writes)
            if target_written and pc == halt_pc:
                halt_cycle = cycle
        elif cycle - halt_cycle >= drain_cycles:
            break

        await RisingEdge(dut.clk)

    log_text = [
        f"(addr=0x{address:08X}, width={width}, data=0x{data:08X})"
        for address, width, data in writes
    ]

    skipped = [write for write in writes if write[0] in marker_addresses]
    assert not skipped, (
        "skipped stores had an architectural effect: expected no marker writes, "
        f"observed write log {log_text}"
    )

    assert halt_cycle is not None, (
        f"expected the target store and then instr_addr = 0x{halt_pc:08X} within "
        f"{max_cycles} cycles, observed write log {log_text}"
    )

    expected = [(target_address, 2, 0x00000000)]
    assert writes == expected, (
        f"write log: expected one word store of 0x00000000 to 0x{target_address:08X}, "
        f"observed {log_text}"
    )
