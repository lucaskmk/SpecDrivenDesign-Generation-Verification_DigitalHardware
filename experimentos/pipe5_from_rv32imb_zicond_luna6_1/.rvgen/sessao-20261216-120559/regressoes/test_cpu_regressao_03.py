import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def addi(rd, rs1, imm):
    return (((imm & 0xFFF) << 20) | (rs1 << 15) |
            (rd << 7) | 0x13)


def load(rd, rs1, imm=0):
    return (((imm & 0xFFF) << 20) | (rs1 << 15) |
            (0x2 << 12) | (rd << 7) | 0x03)


def store(rs2, rs1, imm=0):
    imm &= 0xFFF
    return (((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) |
            (0x2 << 12) | ((imm & 0x1F) << 7) | 0x23)


def add(rd, rs1, rs2):
    return ((rs2 << 20) | (rs1 << 15) | (rd << 7) | 0x33)


def read_word(memory_bytes, addr):
    return sum(memory_bytes.get(addr + offset, 0) << (8 * offset)
               for offset in range(4))


@cocotb.test()
async def regression_load_use_hazards_and_reset(dut):
    program = {
        0x00: addi(1, 0, 0x100),
        0x04: load(2, 1),
        0x08: addi(3, 2, 1),       # Load-use dependency on rs1.
        0x0C: store(3, 1, 4),
        0x10: load(4, 1),
        0x14: add(5, 0, 4),         # Load-use dependency on rs2.
        0x18: store(5, 1, 8),
        0x1C: load(6, 1),
        0x20: addi(7, 0, 9),       # Independent instruction after a load.
        0x24: store(7, 1, 12),
        0x28: load(0, 1),           # A load to x0 must not create a dependency.
        0x2C: addi(8, 0, 3),
        0x30: store(8, 1, 16),
        0x34: 0x0000006F,           # JAL x0, 0.
    }
    halt_instruction = 0x0000006F
    memory_bytes = {0x100: 0x41}
    observed_stores = []

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = halt_instruction
    dut.data_read_data.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"reset PC expected 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"data_write during reset expected 0, observed {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"PC while reset expected 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    dut.rst.value = 0

    for _ in range(80):
        await FallingEdge(dut.clk)

        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, halt_instruction)

        data_addr = int(dut.data_addr.value)
        dut.data_read_data.value = read_word(memory_bytes, data_addr & 0xFFFFFFFC)

        await Timer(1, unit="ns")
        pending_store = None
        if int(dut.data_write.value):
            pending_store = (
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )

        await RisingEdge(dut.clk)
        if pending_store is not None:
            addr, width, write_data = pending_store
            observed_stores.append((addr, width, write_data))
            byte_count = 1 << width
            for offset in range(byte_count):
                memory_bytes[addr + offset] = (write_data >> (8 * offset)) & 0xFF
        await Timer(1, unit="ns")

    expected_stores = [
        (0x104, 0x2, 0x00000042),
        (0x108, 0x2, 0x00000041),
        (0x10C, 0x2, 0x00000009),
        (0x110, 0x2, 0x00000003),
    ]
    assert observed_stores == expected_stores, (
        f"stores expected {expected_stores}, observed {observed_stores}"
    )
    assert read_word(memory_bytes, 0x104) == 0x00000042, (
        f"word at 0x00000104 expected 0x00000042, "
        f"observed 0x{read_word(memory_bytes, 0x104):08X}"
    )
    assert read_word(memory_bytes, 0x108) == 0x00000041, (
        f"word at 0x00000108 expected 0x00000041, "
        f"observed 0x{read_word(memory_bytes, 0x108):08X}"
    )
