import cocotb
from cocotb.triggers import Timer


ROM = {}
MEM = {}
STORE_LOG = []


def addi(rd, rs1, imm):
    imm &= 0xFFF
    return (imm << 20) | (rs1 << 15) | (rd << 7) | 0x13


def add(rd, rs1, rs2):
    return (rs2 << 20) | (rs1 << 15) | (rd << 7) | 0x33


def lw(rd, rs1, imm=0):
    imm &= 0xFFF
    return (imm << 20) | (rs1 << 15) | (0x2 << 12) | (rd << 7) | 0x03


def sw(rs2, rs1, imm=0):
    imm &= 0xFFF
    return (
        (((imm >> 5) & 0x7F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (0x2 << 12)
        | ((imm & 0x1F) << 7)
        | 0x23
    )


def beq(rs1, rs2, offset):
    imm = offset & 0x1FFF
    return (
        (((imm >> 12) & 1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 1) << 7)
        | 0x63
    )


def load_word(address):
    base = address & 0xFFFFFFFC
    return sum((MEM.get(base + i, 0) & 0xFF) << (8 * i) for i in range(4))


def commit_store(address, width, value):
    count = {0: 1, 1: 2, 2: 4}.get(width, 0)
    for i in range(count):
        MEM[address + i] = (value >> (8 * i)) & 0xFF


async def settle_inputs(dut):
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = ROM.get(pc, 0x0000006F) & 0xFFFFFFFF
    address = int(dut.data_addr.value)
    dut.data_read_data.value = load_word(address) & 0xFFFFFFFF
    await Timer(2, unit="ns")


async def tick(dut):
    dut.clk.value = 0
    await settle_inputs(dut)

    if int(dut.data_write.value):
        address = int(dut.data_addr.value)
        width = int(dut.data_width.value)
        value = int(dut.data_write_data.value)
        STORE_LOG.append((address, width, value))
        commit_store(address, width, value)

    dut.clk.value = 1
    await Timer(2, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")


async def start_program(dut, instructions, initial_memory=None):
    global ROM, MEM, STORE_LOG

    ROM = {4 * index: word & 0xFFFFFFFF for index, word in enumerate(instructions)}
    MEM = {}
    STORE_LOG = []
    if initial_memory:
        for address, value in initial_memory.items():
            for i in range(4):
                MEM[address + i] = (value >> (8 * i)) & 0xFF

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    await Timer(2, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"reset PC expected 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, "data_write must be 0 during reset"

    await tick(dut)
    dut.rst.value = 0
    await Timer(2, unit="ns")


@cocotb.test()
async def pipeline_forwarding_and_store_regression(dut):
    """Exercise connected fetch/decode/execute/MEM/WB paths with forwarded operands."""
    await start_program(
        dut,
        [
            addi(1, 0, 0x100),
            addi(2, 0, 7),
            addi(3, 2, 5),
            add(4, 3, 2),
            sw(4, 1, 0),
            0x0000006F,
        ],
    )

    for _ in range(36):
        await tick(dut)

    assert MEM.get(0x100, 0) == 19, (
        f"stored result expected 0x00000013, observed 0x{load_word(0x100):08X}"
    )
    assert (0x100, 2, 19) in STORE_LOG, (
        f"expected word store at 0x00000100 with 0x00000013, observed {STORE_LOG}"
    )


@cocotb.test()
async def load_use_stall_and_forwarding_regression(dut):
    """Check a load followed immediately by a dependent arithmetic instruction."""
    await start_program(
        dut,
        [
            addi(1, 0, 0x100),
            lw(2, 1, 0),
            addi(3, 2, 1),
            sw(3, 1, 4),
            0x0000006F,
        ],
        initial_memory={0x100: 0x7FFFFFFF},
    )

    for _ in range(48):
        await tick(dut)

    assert load_word(0x104) == 0x80000000, (
        f"load-use result expected 0x80000000, observed 0x{load_word(0x104):08X}"
    )
    assert (0x104, 2, 0x80000000) in STORE_LOG, (
        f"expected dependent word store at 0x00000104, observed {STORE_LOG}"
    )


@cocotb.test()
async def taken_branch_flushes_wrong_path_store(dut):
    """A taken branch must prevent a younger store from reaching external memory."""
    await start_program(
        dut,
        [
            addi(1, 0, 0x100),
            addi(2, 0, 0x55),
            beq(2, 2, 8),
            sw(2, 1, 0),
            addi(2, 0, 0x66),
            sw(2, 1, 4),
            0x0000006F,
        ],
    )

    for _ in range(48):
        await tick(dut)

    assert load_word(0x100) == 0, (
        f"wrong-path address 0x00000100 expected 0x00000000, "
        f"observed 0x{load_word(0x100):08X}"
    )
    assert load_word(0x104) == 0x66, (
        f"branch target store expected 0x00000066, observed 0x{load_word(0x104):08X}"
    )
    assert all(entry[0] != 0x100 for entry in STORE_LOG), (
        f"wrong-path store at 0x00000100 was observed: {STORE_LOG}"
    )


@cocotb.test()
async def asynchronous_reset_suppresses_pending_store(dut):
    """Reset while a store is visible must immediately clear the external write."""
    await start_program(
        dut,
        [
            addi(1, 0, 0x100),
            addi(2, 0, 0xA5),
            sw(2, 1, 0),
            0x0000006F,
        ],
    )

    pending_store_seen = False
    for _ in range(24):
        await tick(dut)
        if int(dut.data_write.value):
            pending_store_seen = True
            break

    assert pending_store_seen, "expected the program's store to reach the MEM-stage bus"

    # Assert reset between clock edges: no pending MEM transaction may remain visible.
    dut.rst.value = 1
    await Timer(2, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"asynchronous reset PC expected 0x00000000, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        "data_write must deassert immediately when asynchronous reset is asserted"
    )

    # No clock edge occurred after reset assertion, so the pending store must not commit.
    assert load_word(0x100) == 0, (
        f"reset-aborted store expected memory 0x00000000, "
        f"observed 0x{load_word(0x100):08X}"
    )
