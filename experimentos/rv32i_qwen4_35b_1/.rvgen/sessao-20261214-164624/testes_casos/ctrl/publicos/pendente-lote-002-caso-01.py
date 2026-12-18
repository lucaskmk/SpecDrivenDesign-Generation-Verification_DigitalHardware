import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(asm: str) -> int:
    """Minimal RV32I assembler for producing legal instruction words in tests.

    Supports the subset needed here: lw with I-type encoding.
    Format: lw rd, imm(rs1)   e.g. "lw x31, 123(x17)"

    The operand list is taken as everything after the mnemonic (only the first
    whitespace run separates mnemonic from operands), so commas attached to the
    register token do not create empty fields.
    """
    text = asm.strip()
    fields = text.split(None, 1)
    mnemonic = fields[0]
    operands = fields[1] if len(fields) > 1 else ""

    if mnemonic == "lw":
        # Split "rd, imm(rs1)" into the destination register and the memory term
        tokens = operands.split(",", 1)
        rd_field = tokens[0].strip()
        mem_field = tokens[1].strip()

        rd = int(rd_field.lstrip("xX"), 10)

        open_paren = mem_field.index("(")
        close_paren = mem_field.index(")")
        imm = int(mem_field[:open_paren], 10)
        rs1 = int(mem_field[open_paren + 1:close_paren].lstrip("xX"), 10)

        # I-type encoding: imm[11:0] | rs1 | funct3 | rd | opcode
        # lw: opcode = 0x03 (0000011), funct3 = 0x2 (010)
        instr = (imm & 0xFFF) << 20          # imm occupies bits 31:20
        instr |= (rs1 & 0x1F) << 15          # rs1 occupies bits 19:15
        instr |= 0x2 << 12                   # funct3 = 010 for lw (bits 14:12)
        instr |= (rd & 0x1F) << 7            # rd occupies bits 11:7
        instr |= 0x03                        # opcode = 0000011 (bits 6:0)

        # Keep the stimulus word inside the declared 32-bit width
        return instr & 0xFFFFFFFF

    raise ValueError(f"Unsupported instruction: {asm}")


@cocotb.test()
async def test_load_asserts_mem_read(dut):
    """Focal behavior: a load-class instruction asserts the memory read request.

    Stimulus: one legal RV32I word-load (lw x31, 123(x17)) with distinct
    non-zero destination register (x31), base register (x17), and non-zero
    immediate offset (123).  Single stable vector; no sequence, no state.

    Hand-computed expected tuple from the decode table for lw (word load):
      reg_write=1, alu_src=1, alu_op=0x0 (ADD), mem_read=1, mem_write=0,
      mem_width=0x2 (word), branch=0, jump=0, wb_sel=1
    """
    # Assemble the stimulus: lw x31, 123(x17)
    instr_word = assemble_rv32i("lw x31, 123(x17)")

    # Drive the single input port to a known value
    dut.instr.value = instr_word

    # Wait for combinational settling (entity is purely combinational, no clock)
    await Timer(1, unit="ns")

    # Read all nine outputs.
    # int() conversion on a LogicArray raises ValueError if any bit is
    # undefined (X/Z/U/W/L/H), so a successful conversion proves fully
    # defined logic levels with no high-impedance or unknown state.
    reg_write = int(dut.reg_write.value)
    alu_src = int(dut.alu_src.value)
    alu_op = int(dut.alu_op.value)
    mem_read = int(dut.mem_read.value)
    mem_write = int(dut.mem_write.value)
    mem_width = int(dut.mem_width.value)
    branch = int(dut.branch.value)
    jump = int(dut.jump.value)
    wb_sel = int(dut.wb_sel.value)

    # --- Assert hand-computed expected tuple (independent of any model) ---
    assert reg_write == 1, (
        f"reg_write: expected 1, observed {reg_write}"
    )
    assert alu_src == 1, (
        f"alu_src: expected 1, observed {alu_src}"
    )
    assert alu_op == 0x0, (
        f"alu_op: expected 0x0 (ADD), observed 0x{alu_op:X}"
    )
    assert mem_read == 1, (
        f"mem_read: expected 1, observed {mem_read}"
    )
    assert mem_write == 0, (
        f"mem_write: expected 0, observed {mem_write}"
    )
    assert mem_width == 0x2, (
        f"mem_width: expected 0x2 (word), observed 0x{mem_width:X}"
    )
    assert branch == 0, (
        f"branch: expected 0, observed {branch}"
    )
    assert jump == 0, (
        f"jump: expected 0, observed {jump}"
    )
    assert wb_sel == 1, (
        f"wb_sel: expected 1, observed {wb_sel}"
    )

    # --- Cross-signal invariants evaluated on this vector ---

    # Invariant 1: mem_read and mem_write never both active
    assert not (mem_read == 1 and mem_write == 1), (
        "Invariant violation: mem_read and mem_write both active"
    )
    # Invariant 2: reg_write and mem_write never both active
    assert not (reg_write == 1 and mem_write == 1), (
        "Invariant violation: reg_write and mem_write both active"
    )
    # Invariant 3: branch and jump never both active
    assert not (branch == 1 and jump == 1), (
        "Invariant violation: branch and jump both active"
    )
    # Invariant 4: branch and reg_write never both active
    assert not (branch == 1 and reg_write == 1), (
        "Invariant violation: branch and reg_write both active"
    )
    # Invariant 5: mem_read = 1 implies reg_write = 1 and wb_sel = 1
    if mem_read == 1:
        assert reg_write == 1, (
            "Invariant violation: mem_read active but reg_write inactive"
        )
        assert wb_sel == 1, (
            "Invariant violation: mem_read active but wb_sel inactive"
        )
    # Invariant 6: wb_sel = 1 implies mem_read = 1
    if wb_sel == 1:
        assert mem_read == 1, (
            "Invariant violation: wb_sel active but mem_read inactive"
        )
    # Invariant 7: mem_width in {0x0, 0x1, 0x2}; value 0x3 never produced
    assert mem_width in (0x0, 0x1, 0x2), (
        f"Invariant violation: mem_width = 0x{mem_width:X} not in {{0x0, 0x1, 0x2}}"
    )
    # Invariant 8: alu_op in {0x0..0xA}; reserved codes 0xB..0xF never emitted
    assert alu_op <= 0xA, (
        f"Invariant violation: alu_op = 0x{alu_op:X} is a reserved code"
    )
