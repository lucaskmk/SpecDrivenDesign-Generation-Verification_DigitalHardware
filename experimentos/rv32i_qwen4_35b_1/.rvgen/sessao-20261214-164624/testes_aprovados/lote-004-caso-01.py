import cocotb
from cocotb.triggers import Timer


# ---------------------------------------------------------------------------
# Minimal RV32I assembler helpers (local to this module)
# ---------------------------------------------------------------------------

def _parse_reg(name):
    """Parse a RISC-V register name (x0..x31 or 'zero') to its number."""
    if name in ("x0", "zero"):
        return 0
    return int(name[1:])


def _encode_jal(rd, offset):
    """Encode a JAL instruction (J-type).  Returns a 32-bit integer."""
    if offset < 0:
        u = offset + (1 << 21)
    else:
        u = offset & 0x1FFFFF
    instr = 0
    instr |= ((u >> 20) & 0x1) << 31          # imm[20]  -> bit 31
    instr |= ((u >> 1)  & 0x3FF) << 21        # imm[10:1] -> bits 30:21
    instr |= ((u >> 11) & 0x1) << 20          # imm[11]  -> bit 20
    instr |= ((u >> 12) & 0xFF) << 12         # imm[19:12] -> bits 19:12
    instr |= (rd & 0x1F) << 7                 # rd       -> bits 11:7
    instr |= 0x6F                              # opcode   -> bits 6:0
    return instr & 0xFFFFFFFF


def _encode_beq(rs1, rs2, offset):
    """Encode a BEQ instruction (B-type).  Returns a 32-bit integer."""
    if offset < 0:
        u = offset + (1 << 13)
    else:
        u = offset & 0x1FFF
    instr = 0
    instr |= ((u >> 12) & 0x1) << 31          # imm[12]  -> bit 31
    instr |= ((u >> 5)  & 0x3F) << 25         # imm[10:5] -> bits 30:25
    instr |= (rs2 & 0x1F) << 20               # rs2      -> bits 24:20
    instr |= (rs1 & 0x1F) << 15               # rs1      -> bits 19:15
    # funct3 = 000 for BEQ (bits 14:12 already zero)
    instr |= ((u >> 1) & 0xF) << 8            # imm[4:1] -> bits 11:8
    instr |= ((u >> 11) & 0x1) << 7           # imm[11]  -> bit 7
    instr |= 0x63                              # opcode   -> bits 6:0
    return instr & 0xFFFFFFFF


def _encode_one(line, labels, pc):
    """Encode a single RV32I instruction line."""
    parts = line.replace(",", " ").split()
    op = parts[0]
    if op == "jal":
        rd = _parse_reg(parts[1])
        tgt = parts[2]
        offset = labels[tgt] - pc if tgt in labels else int(tgt, 0)
        return _encode_jal(rd, offset)
    if op == "beq":
        rs1 = _parse_reg(parts[1])
        rs2 = _parse_reg(parts[2])
        tgt = parts[3]
        offset = labels[tgt] - pc if tgt in labels else int(tgt, 0)
        return _encode_beq(rs1, rs2, offset)
    if op == "nop":
        return 0x00000013                      # addi x0, x0, 0
    raise ValueError(f"Unsupported instruction: {op}")


def assemble_rv32i(source):
    """
    Two-pass assembler for a subset of RV32I (jal, beq, nop, labels).
    Returns a list of (address, encoding) pairs.
    """
    lines = [l.strip() for l in source.strip().split("\n")
             if l.strip() and not l.strip().startswith("#")]

    # First pass – resolve labels and compute addresses
    labels = {}
    addr = 0
    for line in lines:
        if ":" in line:
            label = line.partition(":")[0].strip()
            labels[label] = addr
            _, _, rest = line.partition(":")
            rest = rest.strip()
        else:
            rest = line
        if rest:
            addr += 4

    # Second pass – encode instructions
    result = []
    addr = 0
    for line in lines:
        if ":" in line:
            label = line.partition(":")[0].strip()
            labels[label] = addr
            _, _, rest = line.partition(":")
            line = rest.strip()
            if not line:
                continue
        result.append((addr, _encode_one(line, labels, addr)))
        addr += 4
    return result


def _extract_j_imm(instr):
    """Extract the signed J-type immediate from a JAL encoding."""
    imm = 0
    imm |= ((instr >> 31) & 0x1) << 20        # imm[20]
    imm |= ((instr >> 21) & 0x3FF) << 1       # imm[10:1]
    imm |= ((instr >> 20) & 0x1) << 11        # imm[11]
    imm |= ((instr >> 12) & 0xFF) << 12       # imm[19:12]
    if imm & (1 << 20):                       # sign-extend from bit 20
        imm -= (1 << 21)
    return imm


def _extract_b_imm(instr):
    """Extract the signed B-type immediate from a branch encoding."""
    imm = 0
    imm |= ((instr >> 31) & 0x1) << 12        # imm[12]
    imm |= ((instr >> 25) & 0x3F) << 5        # imm[10:5]
    imm |= ((instr >> 8)  & 0xF) << 1         # imm[4:1]
    imm |= ((instr >> 7)  & 0x1) << 11        # imm[11]
    if imm & (1 << 12):                       # sign-extend from bit 12
        imm -= (1 << 13)
    return imm


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_taken_branch_routing(dut):
    """
    Focal behaviour: with selector pair jump='0' / branch_taken='1'
    held stable together with a branch offset, one rising edge outside
    reset loads pc with (current_pc + sext(B)) mod 2^32.
    """

    # ------------------------------------------------------------------
    # 1.  Initialise every input and assert asynchronous reset
    # ------------------------------------------------------------------
    dut.clk.value          = 0
    dut.rst.value          = 1
    dut.imm_b.value        = 0xDEADBEEF
    dut.imm_j.value        = 0x12345678
    dut.imm_i.value        = 0x55555555
    dut.rs1.value          = 0x0F0F0F0F
    dut.branch_taken.value = 0
    dut.jump.value         = 0

    await Timer(1, unit="ns")

    # Precondition check 0 – pc must read 0x00000000 while rst='1'
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during reset, "
        f"got {int(dut.pc.value):#010x}"
    )

    # ------------------------------------------------------------------
    # 2.  Assemble legal RV32I source to derive immediate values
    # ------------------------------------------------------------------
    source = """\
start:
    jal x0, base
    nop
    nop
    nop
base:
    beq x0, x0, target
    nop
    nop
target:
"""
    encodings = assemble_rv32i(source)

    # Locate the JAL (opcode 0x6F) and the BEQ (opcode 0x63, funct3=000)
    jal_enc = None
    beq_enc = None
    for _addr, enc in encodings:
        opcode = enc & 0x7F
        if opcode == 0x6F:
            jal_enc = enc
        elif opcode == 0x63 and ((enc >> 12) & 0x7) == 0x0:
            beq_enc = enc

    assert jal_enc is not None, "No JAL encoding found in assembled source"
    assert beq_enc is not None, "No BEQ encoding found in assembled source"

    imm_j_preamble = _extract_j_imm(jal_enc)   # J-offset  (preamble)
    imm_b_focal    = _extract_b_imm(beq_enc)   # B-offset  (focal branch)

    # ------------------------------------------------------------------
    # 3.  Preamble – establish a non-zero even base via one JAL edge
    # ------------------------------------------------------------------
    dut.rst.value          = 0
    dut.jump.value         = 1
    dut.branch_taken.value = 0
    dut.imm_j.value        = imm_j_preamble
    # Unconsumed ports driven to values distinct from the base and base+4
    dut.imm_b.value        = 0xDEADBEEF
    dut.imm_i.value        = 0x55555555
    dut.rs1.value          = 0x0F0F0F0F

    # One rising edge (preamble edge)
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Precondition check 1 – pc must equal the established base address
    base_addr = imm_j_preamble          # pc was 0, so pc = 0 + imm_j
    assert int(dut.pc.value) == base_addr, (
        f"expected pc={base_addr:#010x} after preamble JAL edge, "
        f"got {int(dut.pc.value):#010x}"
    )

    # ------------------------------------------------------------------
    # 4.  Focal step – taken-branch selector pair, single edge
    # ------------------------------------------------------------------
    # Change ONLY the selector pair and imm_b; keep other operands at
    # mutually distinguishable values so a wrong selection is visible.
    dut.jump.value         = 0
    dut.branch_taken.value = 1
    dut.imm_b.value        = imm_b_focal
    dut.imm_j.value        = 0x12345678   # would give a very different JAL target
    dut.imm_i.value        = 0x2468ACE0   # would give a very different JALR target
    dut.rs1.value          = 0x0F0F0F0F

    # One rising edge (focal edge)
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Focal observation – pc = base + imm_b  (mod 2^32)
    expected_pc = (base_addr + imm_b_focal) & 0xFFFFFFFF
    actual_pc   = int(dut.pc.value)

    # The result must differ from the base and from the sequential target
    assert actual_pc != base_addr, (
        f"pc={actual_pc:#010x} must differ from base {base_addr:#010x}"
    )
    assert actual_pc != ((base_addr + 4) & 0xFFFFFFFF), (
        f"pc={actual_pc:#010x} must differ from sequential target "
        f"{(base_addr + 4) & 0xFFFFFFFF:#010x}"
    )
    assert actual_pc == expected_pc, (
        f"expected pc={expected_pc:#010x} after taken-branch edge, "
        f"got {actual_pc:#010x}"
    )

    # ------------------------------------------------------------------
    # 5.  Registration corollary – pc holds between selector-update cycles
    # ------------------------------------------------------------------
    # Change the unconsumed operand inputs; pc must NOT follow without
    # a rising edge.
    held_pc = actual_pc
    dut.imm_j.value = 0xFFFFFFFF
    dut.imm_i.value = 0xFFFFFFFF
    dut.rs1.value   = 0xFFFFFFFF

    await Timer(5, unit="ns")

    assert int(dut.pc.value) == held_pc, (
        f"expected pc to hold at {held_pc:#010x} between edges, "
        f"got {int(dut.pc.value):#010x}"
    )
