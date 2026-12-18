import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


def assemble_rv32imcb_zicond_zicsr(asm):
    """Assemble a single RV32I/M/B/Zicond/Zicsr instruction into a 32-bit word.

    Supports the subset needed by this test: addi, li, blt, sw, jal.
    Labels are resolved by the caller through the returned label table.
    """
    asm = asm.strip()
    if not asm:
        raise ValueError("empty assembly string")

    # jal x0, label  (halt / unconditional jump)
    if asm.startswith("jal"):
        parts = [p.strip() for p in asm[3:].split(",")]
        rd = parts[0]
        label = parts[1]
        rd_idx = int(rd[1:]) if rd.startswith("x") else 0
        # J-type: imm[20|10:1|11|19:12] | rd | 1101111
        # We encode a placeholder offset; caller patches via label table.
        # For jal x0, 0 the canonical encoding is 0x0000006F.
        if rd_idx == 0 and label == "0":
            return 0x0000006F
        # Generic JAL: we return a word with a zero immediate and let the
        # caller fill in the offset through the label mechanism.
        return (rd_idx << 7) | 0x6F

    # blt rs1, rs2, label
    if asm.startswith("blt"):
        parts = [p.strip() for p in asm[3:].split(",")]
        rs1 = int(parts[0][1:])
        rs2 = int(parts[1][1:])
        # B-type: imm[12|11:10|4:1] | rs2 | rs1 | 100 | imm[4:1|11] | 1100011
        # funct3 = 100 for BLT, opcode = 1100011
        # We encode with a zero immediate placeholder.
        return (rs2 << 20) | (rs1 << 15) | (0x4 << 12) | 0x63

    # sw rs2, imm(rs1)
    if asm.startswith("sw"):
        # Format: sw rs2, imm(rs1)
        # We need to parse "rs2, offset(rs1)"
        paren = asm.index("(")
        close = asm.index(")")
        rs1 = int(asm[paren + 1 : close][1:])
        before = asm[:paren].strip()
        if before.startswith("sw"):
            before = before[2:].strip()
        parts = before.split(",")
        rs2 = int(parts[0].strip()[1:])
        imm = int(parts[1].strip()) if len(parts) > 1 else 0
        # S-type: imm[11:5] | rs2 | rs1 | 010 | imm[4:0] | 0100011
        imm_hi = (imm >> 5) & 0x7F
        imm_lo = imm & 0x1F
        return (imm_hi << 25) | (rs2 << 20) | (rs1 << 15) | (0x2 << 12) | (imm_lo << 7) | 0x23

    # addi rd, rs1, imm  /  li rd, imm
    if asm.startswith("addi") or asm.startswith("li"):
        if asm.startswith("li"):
            # li rd, imm  is pseudo-instruction for addi rd, x0, imm
            parts = [p.strip() for p in asm[2:].split(",")]
            rd = int(parts[0][1:])
            imm = int(parts[1])
            rs1 = 0
        else:
            parts = [p.strip() for p in asm[4:].split(",")]
            rd = int(parts[0][1:])
            rs1 = int(parts[1][1:])
            imm = int(parts[2])
        # I-type: imm[11:0] | rs1 | 000 | rd | 0010011
        imm_enc = imm & 0xFFF
        if imm < 0:
            imm_enc = (imm + 4096) & 0xFFF
        return (imm_enc << 20) | (rs1 << 15) | (rd << 7) | 0x13

    raise ValueError(f"unsupported instruction: {asm}")


def encode_blt_with_offset(rs1, rs2, offset):
    """Encode a BLT instruction with a specific byte offset (must be even, in [-4096,4094])."""
    # B-type immediate encoding for BLT (funct3=100, opcode=1100011)
    # imm[12|11|10:5|4:1|0] mapped to instruction bits:
    #   bit31      = imm[12]
    #   bits[30:25]= imm[10:5]
    #   bits[11:8] = imm[4:1]
    #   bit7       = imm[11]
    #   bits[6:0]  = 1100011
    #   bits[14:12]= 100 (BLT)
    #   bits[24:20]= rs2
    #   bits[19:15]= rs1
    imm = offset
    if imm < 0:
        imm = imm + 8192  # wrap into 13-bit two's complement range
    imm12 = (imm >> 12) & 1
    imm11 = (imm >> 11) & 1
    imm10_5 = (imm >> 5) & 0x3F
    imm4_1 = (imm >> 1) & 0xF

    word = 0
    word |= (imm12 << 31)
    word |= (imm10_5 << 25)
    word |= (rs2 << 20)
    word |= (rs1 << 15)
    word |= (0x4 << 12)  # funct3 = 100 for BLT
    word |= (imm4_1 << 8)
    word |= (imm11 << 7)
    word |= 0x63  # opcode = 1100011
    return word


def encode_sw(rs2, rs1, imm):
    """Encode SW rs2, imm(rs1)."""
    imm_enc = imm & 0xFFF
    if imm < 0:
        imm_enc = (imm + 4096) & 0xFFF
    imm_hi = (imm_enc >> 5) & 0x7F
    imm_lo = imm_enc & 0x1F
    return (imm_hi << 25) | (rs2 << 20) | (rs1 << 15) | (0x2 << 12) | (imm_lo << 7) | 0x23


def encode_addi(rd, rs1, imm):
    """Encode ADDI rd, rs1, imm."""
    imm_enc = imm & 0xFFF
    if imm < 0:
        imm_enc = (imm + 4096) & 0xFFF
    return (imm_enc << 20) | (rs1 << 15) | (rd << 7) | 0x13


def encode_jal_x0_zero():
    """Encode JAL x0, 0 (halt loop)."""
    return 0x0000006F


@cocotb.test()
async def test_blt_signed_negative_one_less_than_one(dut):
    """Reproduce the architectural behavior rejected by official rv32ui-p-blt.

    Official failing case: TEST_BR2_OP_TAKEN(3, blt, -1, 1)
    The branch BLT must be taken when rs1 = -1 (0xFFFFFFFF) and rs2 = 1,
    because signed(-1) < signed(1).  The last instruction in the official
    failure was a SW (store word) at pc=0x00000348, which is the pass-path
    store that the test executes when the branch is correctly taken.

    This test:
      1. Loads x1 = -1 and x2 = 1 via ADDI.
      2. Executes BLT x1, x2, <taken_label>.
      3. If the branch is taken, execution reaches a SW that stores a
         sentinel value to data memory; if not taken, execution falls
         through to a different SW with a different sentinel.
      4. Observes the data-write transaction on the public bus to
         determine which path was taken.
    """
    # --- Clock and reset ---
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(20, unit="ns")
    dut.rst.value = 0
    await Timer(10, unit="ns")

    # --- Build the test program ---
    # Layout (all 32-bit instructions, 4 bytes each):
    #   0x00: addi x1, x0, -1       ; x1 = 0xFFFFFFFF
    #   0x04: addi x2, x0, 1        ; x2 = 0x00000001
    #   0x08: blt  x1, x2, +8       ; if x1 < x2 (signed), goto 0x10
    #   0x0C: sw   x3, 0(x5)        ; NOT-TAKEN path: store sentinel 0xDEAD
    #   0x10: addi x3, x0, 0xBEEF   ; TAKEN path: prepare sentinel
    #   0x14: sw   x3, 4(x5)        ; TAKEN path: store 0xBEEF to addr x5+4
    #   0x18: jal  x0, 0            ; halt

    # Pre-load x5 with a base address and x3 with a known value so the
    # stores are observable.  We use x5 = 0x20000000 as the base.
    # We also need x3 set up before the branch for the not-taken path.

    # Revised layout:
    #   0x00: addi x1, x0, -1       ; x1 = -1
    #   0x04: addi x2, x0, 1        ; x2 = 1
    #   0x08: addi x5, x0, 0x7FF    ; x5 = 0x7FF (base address, fits in 12-bit imm)
    #   0x0C: addi x3, x0, -1       ; x3 = -1 (will be used as sentinel for not-taken)
    #   0x10: blt  x1, x2, +8       ; if taken, goto 0x18
    #   0x14: sw   x3, 0(x5)        ; NOT-TAKEN: store 0xFFFFFFFF to [0x7FF]
    #   0x18: addi x3, x0, 1        ; TAKEN: x3 = 1
    #   0x1C: sw   x3, 4(x5)        ; TAKEN: store 0x00000001 to [0x803]
    #   0x20: jal  x0, 0            ; halt

    # Actually, let's simplify: use a small base address that fits easily.
    # x5 = 0x100 (256), stores go to 0x100 and 0x104.

    program = {}
    pc = 0

    # 0x00: addi x1, x0, -1
    program[pc] = encode_addi(1, 0, -1)
    pc += 4

    # 0x04: addi x2, x0, 1
    program[pc] = encode_addi(2, 0, 1)
    pc += 4

    # 0x08: addi x5, x0, 256  (base address for stores)
    program[pc] = encode_addi(5, 0, 256)
    pc += 4

    # 0x0C: addi x3, x0, -1  (sentinel for not-taken path)
    program[pc] = encode_addi(3, 0, -1)
    pc += 4

    # 0x10: blt x1, x2, +8  (branch to 0x18 if taken)
    # Offset from 0x10 to 0x18 is +8 bytes.
    program[pc] = encode_blt_with_offset(1, 2, 8)
    pc += 4

    # 0x14: sw x3, 0(x5)  -- NOT-TAKEN path
    program[pc] = encode_sw(3, 5, 0)
    pc += 4

    # 0x18: addi x3, x0, 1  -- TAKEN path: set x3 = 1
    program[pc] = encode_addi(3, 0, 1)
    pc += 4

    # 0x1C: sw x3, 4(x5)  -- TAKEN path: store 1 to [x5+4]
    program[pc] = encode_sw(3, 5, 4)
    pc += 4

    # 0x20: jal x0, 0  -- halt
    program[pc] = encode_jal_x0_zero()
    pc += 4

    # --- Instruction memory model ---
    # instr_data is an asynchronous read of 4 bytes at instr_addr.
    # We build a byte-addressable ROM and drive instr_data combinationally.
    rom = {}
    for addr, word in program.items():
        for i in range(4):
            rom[addr + i] = (word >> (8 * i)) & 0xFF

    # --- Data memory model ---
    ram = {}  # 32-bit words, keyed by word address (addr >> 2)

    # --- Harness coroutine ---
    async def harness():
        while True:
            await RisingEdge(dut.clk)
            # Drive instr_data from ROM based on current instr_addr.
            addr = int(dut.instr_addr.value)
            word = 0
            for i in range(4):
                word |= rom.get(addr + i, 0) << (8 * i)
            dut.instr_data.value = word

            # Drive data_read_data from RAM based on current data_addr.
            daddr = int(dut.data_addr.value)
            word_idx = (daddr & 0xFFFFFFFC) >> 2
            dut.data_read_data.value = ram.get(word_idx, 0)

            # Commit data writes on the rising edge.
            if int(dut.data_write.value) == 1 and int(dut.rst.value) == 0:
                width = int(dut.data_width.value)
                wdata = int(dut.data_write_data.value)
                byte_addr = daddr & 3
                if width == 0b10:  # word
                    ram[word_idx] = wdata & 0xFFFFFFFF
                elif width == 0b01:  # halfword
                    existing = ram.get(word_idx, 0)
                    if byte_addr == 0:
                        existing = (existing & 0xFFFF0000) | (wdata & 0xFFFF)
                    else:
                        existing = (existing & 0x0000FFFF) | ((wdata & 0xFFFF) << 16)
                    ram[word_idx] = existing & 0xFFFFFFFF
                elif width == 0b00:  # byte
                    existing = ram.get(word_idx, 0)
                    shift = byte_addr * 8
                    mask = 0xFF << shift
                    existing = (existing & ~mask) | ((wdata & 0xFF) << shift)
                    ram[word_idx] = existing & 0xFFFFFFFF

    cocotb.start_soon(harness())

    # --- Run the program and observe ---
    # We expect the BLT to be taken (signed -1 < 1), so execution should
    # reach 0x18 and store 0x00000001 to address 0x104 (word index 0x41).
    # The not-taken path would store 0xFFFFFFFF to address 0x100 (word index 0x40).

    # Run for enough cycles to complete the program and reach the halt loop.
    max_cycles = 50
    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        # Check if we've reached the halt loop (pc = 0x20).
        current_pc = int(dut.instr_addr.value)
        if current_pc == 0x20:
            break

    # --- Assertions ---
    # The BLT should have been taken, so the store at 0x1C should have
    # written 0x00000001 to address 0x104.
    # Word index for address 0x104 is 0x104 >> 2 = 0x41 = 65.
    taken_store_addr = 0x104
    taken_word_idx = taken_store_addr >> 2
    not_taken_store_addr = 0x100
    not_taken_word_idx = not_taken_store_addr >> 2

    # Check that the taken-path store occurred.
    observed_taken = ram.get(taken_word_idx, None)
    assert observed_taken is not None, (
        f"expected a store to address 0x{taken_store_addr:08X} (taken path), "
        f"but no store was observed; BLT was not taken when it should have been "
        f"(signed -1 < 1)"
    )
    assert observed_taken == 0x00000001, (
        f"expected data at address 0x{taken_store_addr:08X} to be 0x00000001 "
        f"(taken-path sentinel), observed 0x{observed_taken:08X}"
    )

    # Check that the not-taken-path store did NOT occur.
    observed_not_taken = ram.get(not_taken_word_idx, None)
    assert observed_not_taken is None or observed_not_taken == 0x00000000, (
        f"the not-taken path store to address 0x{not_taken_store_addr:08X} "
        f"should not have occurred (BLT should be taken), but observed "
        f"0x{observed_not_taken:08X}"
    )
