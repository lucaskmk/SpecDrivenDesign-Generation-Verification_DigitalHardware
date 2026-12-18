import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge

try:
    from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr
except ImportError:  # fallback if the helper lives on the bare path
    from riscv_asm import assemble_rv32imcb_zicond_zicsr


# Focal causal behavior: the unsigned branch comparator (BLTU).
#
# Official upstream evidence: rv32ui-p-bltu times out (20000 cycles, no tohost
# write, pc stuck at 0x00000038), i.e. the BLTU decision sent the program into a
# non-terminating loop instead of following the architecturally correct path.
#
# Smallest distinguishing legal scenario: a single BLTU on an operand pair whose
# signed and unsigned orders disagree. With rs1 = 0xFFFFFFFF and rs2 = 0x00000001,
# the unsigned order is 0xFFFFFFFF >= 0x00000001, so BLTU must NOT be taken and
# the fall-through store of 0x11111111 to 0x00001000 must commit. A signed
# comparator bug (BLT semantics) would take the branch and instead store
# 0x22222222 to 0x00001004, which is observable on the public data bus.
SOURCE = """
        li   t0, 0xFFFFFFFF
        li   t1, 0x00000001
        li   t2, 0x00001000
        li   t3, 0x11111111
        bltu t0, t1, taken
        sw   t3, 0(t2)
        jal  x0, done
taken:
        li   t3, 0x22222222
        sw   t3, 4(t2)
done:
halt:
        jal  x0, halt
"""


def _assemble(source):
    # Tolerate either a whole-text or a line-list assembler entry point.
    try:
        return assemble_rv32imcb_zicond_zicsr(source)
    except TypeError:
        return assemble_rv32imcb_zicond_zicsr(source.splitlines())


def _program_image():
    # Build a byte-addressed ROM image. Each emitted instruction occupies 2 bytes
    # when its low bits mark a compressed encoding, otherwise 4 bytes.
    prog = _assemble(SOURCE)
    if isinstance(prog, (bytes, bytearray)):
        return bytearray(prog)
    words = prog
    if isinstance(words, tuple) and len(words) == 2:
        words = words[0]
    image = bytearray()
    for word in words:
        value = int(word) & 0xFFFFFFFF
        if (value & 0x3) != 0x3:
            image += value.to_bytes(2, "little")
        else:
            image += value.to_bytes(4, "little")
    return image


def _fetch_word(image, pc):
    # Asynchronous little-endian read of the four bytes at instr_addr.
    acc = 0
    for i in range(4):
        addr = (pc + i) & 0xFFFFFFFF
        byte = image[addr] if addr < len(image) else 0x00
        acc |= byte << (8 * i)
    return acc


@cocotb.test()
async def test_bltu_not_taken_on_unsigned_order(dut):
    # Single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    image = _program_image()
    ram = {}  # word-index -> 32-bit word, the minimum external data memory model

    # Drive every input port to a known value and apply the asynchronous reset.
    dut.rst.value = 1
    dut.instr_data.value = _fetch_word(image, 0x00000000)
    dut.data_read_data.value = 0x00000000
    await Timer(2, unit="ns")

    # Initialization sanity: reset forces the fetch address and quiets the bus.
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr = 0x00000000 under reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write = 0 under reset, "
        f"observed {int(dut.data_write.value)}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    stores = []      # every public store transaction observed, in order
    pending = None   # store captured during the cycle that is about to commit
    pc_trace = []    # committed fetch address per cycle

    for _ in range(64):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        # Commit the store whose cycle just ended (architectural write at the edge).
        if pending is not None:
            addr, width, data = pending
            idx = addr >> 2
            word = ram.get(idx, 0x00000000)
            off = addr & 0x3
            if width == 0b10:          # word
                word = data & 0xFFFFFFFF
            elif width == 0b01:        # halfword
                if off == 0:
                    word = (word & 0xFFFF0000) | (data & 0x0000FFFF)
                else:
                    word = (word & 0x0000FFFF) | ((data & 0x0000FFFF) << 16)
            else:                      # byte
                shift = off * 8
                word = (word & ~(0x000000FF << shift)) | ((data & 0x000000FF) << shift)
            ram[idx] = word & 0xFFFFFFFF
            pending = None

        pc = int(dut.instr_addr.value)
        pc_trace.append(pc)

        # Serve the asynchronous data read from the memory model.
        addr = int(dut.data_addr.value)
        dut.data_read_data.value = ram.get(addr >> 2, 0x00000000)

        # Capture this cycle's store transaction (it commits at the next edge).
        if int(dut.data_write.value) == 1:
            pending = (
                addr,
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )
            stores.append(pending)

        # Present the next instruction for the cycle that follows this edge.
        dut.instr_data.value = _fetch_word(image, pc)

    # The program must reach and hold the halt loop (the official run timed out).
    assert pc_trace[-1] == pc_trace[-2], (
        f"expected the program to terminate in the halt loop, "
        f"last two pcs 0x{pc_trace[-1]:08X} and 0x{pc_trace[-2]:08X}"
    )

    # Focal observation: exactly one store, the fall-through (BLTU not taken) one.
    assert len(stores) == 1, (
        f"expected exactly one store (BLTU not taken), observed {len(stores)}: "
        + ", ".join(
            f"addr=0x{a:08X} width=0b{w:02b} data=0x{d:08X}" for a, w, d in stores
        )
    )

    addr, width, data = stores[0]
    assert addr == 0x00001000, (
        f"expected store address 0x00001000, observed 0x{addr:08X}"
    )
    assert width == 0b10, (
        f"expected data_width 0b10 (word), observed 0b{width:02b}"
    )
    assert data == 0x11111111, (
        f"expected store data 0x11111111, observed 0x{data:08X}"
    )

    # Committed memory state: only the fall-through word changed; the taken-path
    # marker was never written anywhere.
    assert ram.get(0x1000 >> 2, 0x00000000) == 0x11111111, (
        f"expected ram[0x00001000] = 0x11111111, "
        f"observed 0x{ram.get(0x1000 >> 2, 0x00000000):08X}"
    )
    assert ram.get(0x1004 >> 2, 0x00000000) == 0x00000000, (
        f"expected ram[0x00001004] = 0x00000000 (branch not taken), "
        f"observed 0x{ram.get(0x1004 >> 2, 0x00000000):08X}"
    )
    assert 0x22222222 not in ram.values(), (
        "taken-path marker 0x22222222 must never be written when BLTU is not taken"
    )
