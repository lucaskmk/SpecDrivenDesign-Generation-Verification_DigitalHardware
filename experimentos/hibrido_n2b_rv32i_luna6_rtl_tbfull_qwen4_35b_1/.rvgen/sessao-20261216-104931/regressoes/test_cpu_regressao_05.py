import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


# ---------------------------------------------------------------------------
# Instruction encoders (independent of the DUT, used only to build the ROM)
# ---------------------------------------------------------------------------

def enc_addi(rd, rs1, imm):
    """I-type ADDI: opcode 0010011, funct3 000."""
    imm &= 0xFFF
    return ((imm << 20) | (rs1 << 15) | (0 << 12) | (rd << 7) | 0x13) & 0xFFFFFFFF


def enc_jal(rd, offset):
    """J-type JAL: opcode 1101111. offset is a signed even byte offset."""
    instr = 0
    instr |= ((offset >> 20) & 1) << 31          # imm[20]
    instr |= ((offset >> 1) & 0x3FF) << 21       # imm[10:1]
    instr |= ((offset >> 11) & 1) << 20          # imm[11]
    instr |= ((offset >> 12) & 0xFF) << 12       # imm[19:12]
    instr |= (rd << 7)
    instr |= 0x6F
    return instr & 0xFFFFFFFF


def enc_jalr(rd, rs1, imm):
    """I-type JALR: opcode 1100111, funct3 000."""
    imm &= 0xFFF
    return ((imm << 20) | (rs1 << 15) | (0 << 12) | (rd << 7) | 0x67) & 0xFFFFFFFF


def enc_branch(funct3, rs1, rs2, offset):
    """B-type branch: opcode 1100011. offset is a signed even byte offset."""
    instr = 0
    instr |= ((offset >> 12) & 1) << 31          # imm[12]
    instr |= ((offset >> 5) & 0x3F) << 25        # imm[10:5]
    instr |= ((offset >> 1) & 0xF) << 8          # imm[4:1]
    instr |= ((offset >> 11) & 1) << 7           # imm[11]
    instr |= (rs2 << 20)
    instr |= (rs1 << 15)
    instr |= (funct3 << 12)
    instr |= 0x63
    return instr & 0xFFFFFFFF


def enc_sw(rs1, rs2, imm):
    """S-type SW: opcode 0100011, funct3 010."""
    imm &= 0xFFF
    instr = 0
    instr |= ((imm >> 5) & 0x7F) << 25           # imm[11:5]
    instr |= (rs2 << 20)
    instr |= (rs1 << 15)
    instr |= (2 << 12)                           # funct3 = 010
    instr |= (imm & 0x1F) << 7                   # imm[4:0]
    instr |= 0x23
    return instr & 0xFFFFFFFF


# ---------------------------------------------------------------------------
# DUT helpers
# ---------------------------------------------------------------------------

async def reset_cpu(dut):
    """Assert asynchronous reset, then deassert without a clock edge."""
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(2, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")


def apply_store(ram, info):
    """Apply a captured store transaction to the little-endian RAM model."""
    addr = info["addr"]
    width = info["width"]
    data = info["data"]
    word_addr = addr & 0xFFFFFFFC
    word = ram.get(word_addr, 0x00000000)
    offset = addr & 3
    if width == 0:          # byte
        shift = offset * 8
        mask = 0xFF << shift
        word = (word & ~mask) | ((data & 0xFF) << shift)
    elif width == 1:        # halfword (offset 0 or 2)
        shift = offset * 8
        mask = 0xFFFF << shift
        word = (word & ~mask) | ((data & 0xFFFF) << shift)
    elif width == 2:        # word
        word = data & 0xFFFFFFFF
    ram[word_addr] = word & 0xFFFFFFFF


async def step(dut, rom, ram=None):
    """
    Advance the DUT by one rising clock edge.

    Assumes dut.instr_data already holds the instruction for the current PC.
    Returns (new_pc, store_info). store_info is None for non-store instructions.
    """
    # Let combinational outputs settle from the current instruction and inputs.
    await Timer(1, unit="ns")

    data_addr = int(dut.data_addr.value)
    data_write = int(dut.data_write.value)
    data_width = int(dut.data_width.value)
    data_write_data = int(dut.data_write_data.value)

    # Provide asynchronous load data from the RAM model (or zero if unused).
    if ram is not None:
        word_addr = data_addr & 0xFFFFFFFC
        dut.data_read_data.value = ram.get(word_addr, 0x00000000)
    else:
        dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    # Capture the store transaction presented during this instruction cycle.
    store_info = None
    if data_write == 1:
        store_info = {
            "addr": data_addr,
            "width": data_width,
            "data": data_write_data,
        }

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Commit the store on the rising edge.
    if store_info is not None and ram is not None:
        apply_store(ram, store_info)

    new_pc = int(dut.instr_addr.value)
    # Prepare the instruction word for the next cycle.
    dut.instr_data.value = rom.get(new_pc, 0x00000000)
    return new_pc, store_info


# ---------------------------------------------------------------------------
# Regression tests
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_jal_next_pc_exact_failure(dut):
    """
    Exact failure evidence: the broken VHDL line computed the JAL next PC as
    resize(unsigned(pc), 33) + resize(signed(imm_j), 33). This test exercises
    JAL with a positive and a negative J immediate and checks that the next
    PC equals PC + J (modulo 2^32). It also verifies that JAL does not
    present a store.
    """
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    rom = {}
    # 0x00: JAL x1, +8   -> next PC = 0x08
    rom[0x00] = enc_jal(1, 8)
    # 0x08: JAL x1, -4   -> next PC = 0x04
    rom[0x08] = enc_jal(1, -4)
    # 0x04: halt (reached after the negative-offset JAL)
    rom[0x04] = enc_jal(0, 0)

    await reset_cpu(dut)
    dut.instr_data.value = rom[0x00]
    await Timer(1, unit="ns")

    # Positive offset: PC 0x00 + 8 = 0x08
    new_pc, store_info = await step(dut, rom)
    assert store_info is None, (
        f"Expected no store for JAL, got store at 0x{store_info['addr']:08X}"
    )
    assert new_pc == 0x00000008, (
        f"Expected JAL next PC 0x00000008, got 0x{new_pc:08X}"
    )

    # Negative offset: PC 0x08 + (-4) = 0x04
    new_pc, store_info = await step(dut, rom)
    assert store_info is None, (
        f"Expected no store for JAL, got store at 0x{store_info['addr']:08X}"
    )
    assert new_pc == 0x00000004, (
        f"Expected JAL next PC 0x00000004, got 0x{new_pc:08X}"
    )


@cocotb.test()
async def test_jal_x0_zero_halt(dut):
    """
    Closely related edge case: JAL x0, 0 is the halt loop. The PC must remain
    at the same address on successive rising edges.
    """
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    rom = {0x00: enc_jal(0, 0)}

    await reset_cpu(dut)
    dut.instr_data.value = rom[0x00]
    await Timer(1, unit="ns")

    for cycle in range(4):
        new_pc, store_info = await step(dut, rom)
        assert store_info is None, (
            f"Expected no store for JAL x0,0 on cycle {cycle}, "
            f"got store at 0x{store_info['addr']:08X}"
        )
        assert new_pc == 0x00000000, (
            f"Expected halt PC 0x00000000 on cycle {cycle}, "
            f"got 0x{new_pc:08X}"
        )


@cocotb.test()
async def test_branch_taken_next_pc(dut):
    """
    Closely related edge case: the other broken VHDL line computed the taken
    branch next PC as resize(unsigned(pc), 33) + resize(signed(imm_b), 33).
    This test exercises BEQ, BNE, BLT, BGE, BLTU and BGEU with taken and
    not-taken cases and checks the next PC against PC + B or PC + 4.
    """
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    rom = {}
    # 0x00: ADDI x1, x0, 5        (x1 = 0x00000005)
    rom[0x00] = enc_addi(1, 0, 5)
    # 0x04: ADDI x2, x0, -3       (x2 = 0xFFFFFFFD, signed -3)
    rom[0x04] = enc_addi(2, 0, -3 & 0xFFF)
    # 0x08: BLT  x1, x2, +12      (signed 5 < -3 is false -> not taken -> 0x0C)
    rom[0x08] = enc_branch(0b100, 1, 2, 12)
    # 0x0C: BLTU x1, x2, +12      (unsigned 5 < 0xFFFFFFFD is true -> taken -> 0x18)
    rom[0x0C] = enc_branch(0b110, 1, 2, 12)
    # 0x10, 0x14: dummy (skipped by the taken BLTU)
    rom[0x10] = enc_jal(0, 0)
    rom[0x14] = enc_jal(0, 0)
    # 0x18: BGE  x1, x2, +12      (signed 5 >= -3 is true -> taken -> 0x24)
    rom[0x18] = enc_branch(0b101, 1, 2, 12)
    # 0x1C, 0x20: dummy
    rom[0x1C] = enc_jal(0, 0)
    rom[0x20] = enc_jal(0, 0)
    # 0x24: BNE  x1, x2, +12      (5 != -3 is true -> taken -> 0x30)
    rom[0x24] = enc_branch(0b001, 1, 2, 12)
    # 0x28, 0x2C: dummy
    rom[0x28] = enc_jal(0, 0)
    rom[0x2C] = enc_jal(0, 0)
    # 0x30: BEQ  x1, x1, +12      (equal -> taken -> 0x3C)
    rom[0x30] = enc_branch(0b000, 1, 1, 12)
    # 0x34, 0x38: dummy
    rom[0x34] = enc_jal(0, 0)
    rom[0x38] = enc_jal(0, 0)
    # 0x3C: BGEU x1, x2, +12      (unsigned 5 >= 0xFFFFFFFD is false -> not taken -> 0x40)
    rom[0x3C] = enc_branch(0b111, 1, 2, 12)
    # 0x40: halt
    rom[0x40] = enc_jal(0, 0)

    await reset_cpu(dut)
    dut.instr_data.value = rom[0x00]
    await Timer(1, unit="ns")

    # 0x00 -> 0x04 (ADDI x1)
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000004, (
        f"Expected PC 0x00000004 after ADDI x1, got 0x{new_pc:08X}"
    )

    # 0x04 -> 0x08 (ADDI x2)
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000008, (
        f"Expected PC 0x00000008 after ADDI x2, got 0x{new_pc:08X}"
    )

    # 0x08: BLT not taken -> 0x0C
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x0000000C, (
        f"Expected BLT not-taken next PC 0x0000000C, got 0x{new_pc:08X}"
    )

    # 0x0C: BLTU taken -> 0x18
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000018, (
        f"Expected BLTU taken next PC 0x00000018, got 0x{new_pc:08X}"
    )

    # 0x18: BGE taken -> 0x24
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000024, (
        f"Expected BGE taken next PC 0x00000024, got 0x{new_pc:08X}"
    )

    # 0x24: BNE taken -> 0x30
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000030, (
        f"Expected BNE taken next PC 0x00000030, got 0x{new_pc:08X}"
    )

    # 0x30: BEQ taken -> 0x3C
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x0000003C, (
        f"Expected BEQ taken next PC 0x0000003C, got 0x{new_pc:08X}"
    )

    # 0x3C: BGEU not taken -> 0x40
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000040, (
        f"Expected BGEU not-taken next PC 0x00000040, got 0x{new_pc:08X}"
    )


@cocotb.test()
async def test_jalr_target_bit0_clear(dut):
    """
    Closely related edge case: JALR computes next PC = (rs1 + I) & 0xFFFFFFFE.
    This test checks that bit 0 of the computed target is cleared while the
    remaining bits are preserved, for both a target with bit 0 set and a
    target with bit 0 already clear.
    """
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    rom = {}
    # 0x000: ADDI x1, x0, 0x100       (x1 = 0x00000100)
    rom[0x000] = enc_addi(1, 0, 0x100)
    # 0x004: JALR x2, x1, 5           (target = 0x105 -> bit0 clear -> 0x104)
    rom[0x004] = enc_jalr(2, 1, 5)
    # 0x104: ADDI x3, x0, 0x200       (x3 = 0x00000200)
    rom[0x104] = enc_addi(3, 0, 0x200)
    # 0x108: JALR x4, x3, 4           (target = 0x204, bit0 already clear)
    rom[0x108] = enc_jalr(4, 3, 4)
    # 0x204: halt
    rom[0x204] = enc_jal(0, 0)

    await reset_cpu(dut)
    dut.instr_data.value = rom[0x000]
    await Timer(1, unit="ns")

    # 0x000 -> 0x004 (ADDI x1)
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000004, (
        f"Expected PC 0x00000004 after ADDI x1, got 0x{new_pc:08X}"
    )

    # 0x004: JALR with bit0 set in raw target -> 0x104
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000104, (
        f"Expected JALR target 0x00000104 (bit0 cleared), got 0x{new_pc:08X}"
    )

    # 0x104 -> 0x108 (ADDI x3)
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000108, (
        f"Expected PC 0x00000108 after ADDI x3, got 0x{new_pc:08X}"
    )

    # 0x108: JALR with bit0 already clear -> 0x204
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000204, (
        f"Expected JALR target 0x00000204, got 0x{new_pc:08X}"
    )

    # 0x204: halt holds PC
    new_pc, _ = await step(dut, rom)
    assert new_pc == 0x00000204, (
        f"Expected halt PC 0x00000204, got 0x{new_pc:08X}"
    )


@cocotb.test()
async def test_jal_link_and_store(dut):
    """
    Closely related edge case: JAL writes PC + 4 to rd. This test executes a
    JAL, then stores the link value to RAM with SW and checks both the store
    transaction on the public bus and the committed RAM word.
    """
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    rom = {}
    ram = {}

    # 0x00: ADDI x1, x0, 0x123       (x1 = 0x00000123, not used as store source)
    rom[0x00] = enc_addi(1, 0, 0x123)
    # 0x04: JAL  x2, +8              (x2 = 0x08, next PC = 0x0C)
    rom[0x04] = enc_jal(2, 8)
    # 0x08: dummy (skipped)
    rom[0x08] = enc_jal(0, 0)
    # 0x0C: ADDI x3, x0, 0x200       (x3 = 0x00000200, store base address)
    rom[0x0C] = enc_addi(3, 0, 0x200)
    # 0x10: SW   x2, 0(x3)           (store link value 0x08 to 0x00000200)
    rom[0x10] = enc_sw(3, 2, 0)
    # 0x14: halt
    rom[0x14] = enc_jal(0, 0)

    await reset_cpu(dut)
    dut.instr_data.value = rom[0x00]
    await Timer(1, unit="ns")

    # 0x00 -> 0x04 (ADDI x1)
    new_pc, _ = await step(dut, rom, ram)
    assert new_pc == 0x00000004, (
        f"Expected PC 0x00000004 after ADDI x1, got 0x{new_pc:08X}"
    )

    # 0x04: JAL x2, +8 -> 0x0C, x2 = 0x08
    new_pc, _ = await step(dut, rom, ram)
    assert new_pc == 0x0000000C, (
        f"Expected JAL next PC 0x0000000C, got 0x{new_pc:08X}"
    )

    # 0x0C -> 0x10 (ADDI x3)
    new_pc, _ = await step(dut, rom, ram)
    assert new_pc == 0x00000010, (
        f"Expected PC 0x00000010 after ADDI x3, got 0x{new_pc:08X}"
    )

    # 0x10: SW x2, 0(x3) -> store 0x08 at 0x00000200
    new_pc, store_info = await step(dut, rom, ram)
    assert new_pc == 0x00000014, (
        f"Expected PC 0x00000014 after SW, got 0x{new_pc:08X}"
    )
    assert store_info is not None, "Expected a store transaction for SW"
    assert store_info["addr"] == 0x00000200, (
        f"Expected store address 0x00000200, got 0x{store_info['addr']:08X}"
    )
    assert store_info["width"] == 2, (
        f"Expected store width 2 (word), got {store_info['width']}"
    )
    assert store_info["data"] == 0x00000008, (
        f"Expected store data 0x00000008 (JAL link), "
        f"got 0x{store_info['data']:08X}"
    )

    # Verify the RAM model committed the word store.
    assert ram.get(0x00000200, 0x00000000) == 0x00000008, (
        f"Expected RAM[0x00000200] = 0x00000008, "
        f"got 0x{ram.get(0x00000200, 0x00000000):08X}"
    )
