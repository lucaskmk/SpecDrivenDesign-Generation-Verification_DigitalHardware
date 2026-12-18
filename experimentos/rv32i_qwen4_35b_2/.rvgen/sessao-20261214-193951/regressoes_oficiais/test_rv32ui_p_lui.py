import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lui_srai_word_store(dut):
    # Focal behavior: `lui x1, 0xfffff` followed by `srai x1, x1, 1` must produce
    # 0xFFFFF800. This is the architectural result rejected by the official
    # rv32ui-p-lui suite (TEST_CASE 3). The register file has no public read port,
    # so the result is observed through a single word store.
    program = assemble_rv32i(
        "lui x1, 0xfffff\n"
        "srai x1, x1, 1\n"
        "sw x1, 0x40(x0)\n"
        "halt: jal x0, halt\n"
    )

    # Instruction memory: 1-D array of 32-bit words with a range guard.
    rom = [0x00000000] * 16
    for pc, word in program.items():
        idx = pc // 4
        if 0 <= idx < len(rom):
            rom[idx] = word

    def fetch(pc):
        return rom[pc // 4] if 0 <= pc // 4 < len(rom) else 0x00000000

    # Minimal external data memory: byte-addressable RAM.
    mem = bytearray(0x100)

    def read_word(base):
        return (
            int.from_bytes(mem[base:base + 4], "little")
            if 0 <= base and base + 4 <= len(mem)
            else 0x00000000
        )

    # Drive every input port to a known value before the first observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # One clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Asynchronous, active-high reset: assert, settle, release.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle 0: pc = 0x00000000 (LUI). Retire on the first rising edge.
    dut.instr_data.value = fetch(int(dut.instr_addr.value))
    dut.data_read_data.value = read_word(int(dut.data_addr.value) & 0xFFFFFFFC)
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Cycle 1: pc = 0x00000004 (SRAI). Retire on the second rising edge.
    dut.instr_data.value = fetch(int(dut.instr_addr.value))
    dut.data_read_data.value = read_word(int(dut.data_addr.value) & 0xFFFFFFFC)
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Cycle 2: pc = 0x00000008 (SW). This is the focal store transaction.
    dut.instr_data.value = fetch(int(dut.instr_addr.value))
    dut.data_read_data.value = read_word(int(dut.data_addr.value) & 0xFFFFFFFC)
    await Timer(1, unit="ns")

    # Sample the public store outputs while the store cycle is stable.
    obs_write = int(dut.data_write.value)
    obs_addr = int(dut.data_addr.value)
    obs_width = int(dut.data_width.value)
    obs_data = int(dut.data_write_data.value)

    assert obs_write == 1, (
        f"expected data_write = 1 for the SW store, observed {obs_write}"
    )
    assert obs_addr == 0x00000040, (
        f"expected data_addr = 0x00000040, observed 0x{obs_addr:08X}"
    )
    assert obs_width == 0x2, (
        f"expected data_width = 0x2 (word), observed 0x{obs_width:X}"
    )
    assert obs_data == 0xFFFFF800, (
        f"expected data_write_data = 0xFFFFF800, observed 0x{obs_data:08X}"
    )

    # The external memory commits the write at the rising edge that ends the
    # store cycle; apply that edge, then update the Python memory model.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    if obs_write == 1:
        base = obs_addr & 0xFFFFFFFC
        mem[base + 0] = obs_data & 0xFF
        mem[base + 1] = (obs_data >> 8) & 0xFF
        mem[base + 2] = (obs_data >> 16) & 0xFF
        mem[base + 3] = (obs_data >> 24) & 0xFF

    # Verify the committed word through the external memory model.
    committed = read_word(0x00000040)
    assert committed == 0xFFFFF800, (
        f"expected committed word 0xFFFFF800 at 0x00000040, "
        f"observed 0x{committed:08X}"
    )
